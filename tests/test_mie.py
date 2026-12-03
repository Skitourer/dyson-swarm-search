"""Tests of the Mie extinction module and its reference-file handling, on fictitious data."""

import cmath
import io
import math
import zipfile
from pathlib import Path

import numpy as np
import pytest

from dyson_swarm_search import archive, cli, mie

CONSTANT_INDEX = 1.7 + 0.03j


def wiscombe_small_particle_extinction(x: float, m_bh: complex) -> float:
    """Q_ext from the small-particle formulas of Wiscombe 1980 (Applied Optics 19, 1505,
    section IV), exact to 6 significant digits when |m| x <= 0.1."""
    m = m_bh.conjugate()  # Wiscombe writes m = m_Re - i m_Im
    m2 = m * m
    d = (
        m2
        + 2
        + (1 - 0.7 * m2) * x**2
        - (8 * m2**2 - 385 * m2 + 350) / 1400 * x**4
        + 2j * (m2 - 1) / 3 * x**3 * (1 - x**2 / 10)
    )
    a1 = 2j * (m2 - 1) / 3 * (1 - x**2 / 10 + (4 * m2 + 5) / 1400 * x**4) / d
    b1 = 1j * x**2 * (m2 - 1) / 45 * (1 + (2 * m2 - 5) / 70 * x**2) / (1 - (2 * m2 - 5) / 30 * x**2)
    a2 = 1j * x**2 * (m2 - 1) / 15 * (1 - x**2 / 14) / (2 * m2 + 3 - (2 * m2 - 7) / 14 * x**2)
    return 6 * x * (a1 + b1 + 5 / 3 * a2).real


@pytest.mark.parametrize(("x", "m"), [(0.05, 1.7 + 0.03j), (0.05, 1.5 + 0j), (0.03, 1.33 + 0.5j)])
def test_matches_wiscombe_small_particle_formulas(x: float, m: complex) -> None:
    expected = wiscombe_small_particle_extinction(x, m)
    assert mie.extinction_efficiency(x, m) == pytest.approx(expected, rel=1e-6)


def test_reproduces_the_bohren_huffman_example() -> None:
    # CALLBH example (Bohren & Huffman 1983, p. 479, lines 18-26): radius 0.525 um,
    # wavelength 0.6328 um, m = 1.55; printed QEXT = .310543E+01 (p. 482).
    x = 2 * math.pi * 0.525 / 0.6328
    assert mie.extinction_efficiency(x, 1.55 + 0j) == pytest.approx(3.10543, abs=5e-6)


def test_small_grains_follow_the_rayleigh_limit() -> None:
    # Q_abs = 4x Im((m^2-1)/(m^2+2)) and Q_sca = 8/3 x^4 |(m^2-1)/(m^2+2)|^2 (Bohren &
    # Huffman 1983, eqs. 5.11 and 5.12, p. 136).
    x = 0.01
    polarizability = (CONSTANT_INDEX**2 - 1) / (CONSTANT_INDEX**2 + 2)
    expected = 4 * x * polarizability.imag + 8 / 3 * x**4 * abs(polarizability) ** 2
    assert mie.extinction_efficiency(x, CONSTANT_INDEX) == pytest.approx(expected, rel=1e-3)


def test_large_grains_follow_the_asymptotic_mean_extinction() -> None:
    # Ripple-averaged Q_ext of Nussenzveig & Wiscombe 1980 (Phys. Rev. Lett. 45, 1490,
    # eq. 1), accurate to about 1e-5 relative at x >= 1000; the x^-1 term is damped by
    # absorption here (exp(-2 kappa x) ~ exp(-40)). The edge term alone is 0.0126.
    m = 1.5 + 0.01j
    last = (
        cmath.exp(1j * cmath.pi / 3) * (m**2 - 1) ** -1.5 * (m**2 + 1) * (2 * m**4 - 6 * m**2 + 3)
    ).imag
    xs = np.arange(2000.0, 2100.0, 0.25)
    asymptotic = (
        2
        + 1.9923861 * xs ** (-2 / 3)
        - 0.7153537 * xs ** (-4 / 3)
        - 0.3320643 * last * xs ** (-5 / 3)
    )
    computed = [mie.extinction_efficiency(float(x), m) for x in xs]
    assert float(np.mean(computed)) == pytest.approx(float(np.mean(asymptotic)), abs=1e-4)


def test_series_terms_follow_wiscombe_and_refuse_extrapolation() -> None:
    assert mie.series_terms(1.0) == 6  # x + 4 x^(1/3) + 1
    assert mie.series_terms(1000.0) == 1042  # x + 4.05 x^(1/3) + 2 = 1042.5 -> 1042
    with pytest.raises(ValueError, match="20,000"):
        mie.series_terms(30_000.0)


@pytest.mark.parametrize(
    ("x", "m", "message"),
    [(0.0, 1.5 + 0j, "size_parameter"), (1.0, 1.5 - 0.1j, "imaginary part")],
)
def test_rejects_unphysical_inputs(x: float, m: complex, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        mie.extinction_efficiency(x, m)


def narrow_band(centre_micron: float) -> mie.Passband:
    wavelengths = np.linspace(centre_micron - 0.005, centre_micron + 0.005, 5)
    return mie.Passband(wavelengths, np.ones(5))


def test_color_slope_is_grey_for_large_grains() -> None:
    slope = mie.color_slope(
        50.0, lambda _: CONSTANT_INDEX, narrow_band(0.5), narrow_band(0.8), 3000.0
    )
    assert slope == pytest.approx(1.0, abs=0.02)


def test_color_slope_of_tiny_absorbing_grains_scales_as_inverse_wavelength() -> None:
    # Absorption dominates in the Rayleigh limit: Q_ext is proportional to 1/lambda.
    slope = mie.color_slope(
        0.001, lambda _: CONSTANT_INDEX, narrow_band(0.5), narrow_band(0.8), 3000.0
    )
    assert slope == pytest.approx(0.8 / 0.5, rel=0.01)


PASSBAND_TEXT = "\n".join(
    f"{wavelength:.1f} {g} 0.0 {bp} 0.0 {rp} 0.0"
    for wavelength, g, bp, rp in [
        (400.0, 0.1, 0.5, 99.99),
        (500.0, 0.5, 0.6, 99.99),
        (700.0, 0.6, 99.99, 0.4),
        (800.0, 0.4, 99.99, 0.5),
    ]
)
DRAINE_TEXT = """ ICOMP=17: fictitious silicate
  0.1000 = grain radius (micron)
  wave(um)      eps_1-1    eps_2      Re(n)-1     Im(n)
1.000000E+00  1.8E+00 1.0E-01  7.0E-01 3.0E-02
1.000000E-01  1.9E+00 1.0E-01  8.0E-01 5.0E-02
"""


def test_parses_passbands_and_drops_undefined_responses() -> None:
    passbands = mie.parse_gaia_passbands(PASSBAND_TEXT)
    assert passbands["BP"].wavelength_micron.tolist() == [0.4, 0.5]
    assert passbands["RP"].response.tolist() == [0.4, 0.5]
    assert len(passbands["G"].response) == 4


# Fictitious rows in the layout of the Gaia DR4 file ExtPhotSystemDR4_v3.5.txt: fixed-width
# columns, responses in E notation, BP and RP both undefined at the blue and red ends.
UNDEFINED = "99.99"
DR4_PASSBAND_TEXT = "\n".join(
    f"{wavelength:7.2f}" + "".join(f"{cell:>16}" for cell in cells)
    for wavelength, *cells in [
        (320.0, "1.0000000E-08", "1.0000000E-09", UNDEFINED, UNDEFINED, UNDEFINED, UNDEFINED),
        (500.0, "6.0000000E-01", "2.0000000E-02", "6.2000000E-01", "3.0E-02", UNDEFINED, UNDEFINED),
        (700.0, "5.0000000E-01", "2.0E-02", "1.0000000E-03", "1.0E-04", "4.0000000E-01", "2.0E-02"),
        (1100.0, "4.0000000E-05", "4.0E-06", UNDEFINED, UNDEFINED, "3.6000000E-04", "3.0E-05"),
    ]
)


def test_parses_passbands_in_the_dr4_layout() -> None:
    passbands = mie.parse_gaia_passbands(DR4_PASSBAND_TEXT)
    assert passbands["G"].wavelength_micron.tolist() == [0.32, 0.5, 0.7, 1.1]
    assert passbands["BP"].wavelength_micron.tolist() == [0.5, 0.7]
    assert passbands["RP"].wavelength_micron.tolist() == [0.7, 1.1]
    assert passbands["RP"].response.tolist() == [0.4, 3.6e-4]


def test_parses_and_interpolates_refractive_index() -> None:
    wavelengths, indices = mie.parse_draine_refractive_index(DRAINE_TEXT)
    assert wavelengths.tolist() == [0.1, 1.0]
    index = mie.interpolated_index(wavelengths, indices)
    middle = index(math.sqrt(0.1))  # halfway in log wavelength
    assert middle.real == pytest.approx(1.75)
    assert middle.imag == pytest.approx(0.04)
    with pytest.raises(ValueError, match="outside"):
        index(2.0)


def zipped(member: str, text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive_file:
        archive_file.writestr(member, text)
    return buffer.getvalue()


def test_reference_files_are_downloaded_once(tmp_path: Path) -> None:
    calls: list[str] = []

    def fake_fetch(url: str) -> bytes:
        calls.append(url)
        return zipped("folder/passband.dat", PASSBAND_TEXT)

    texts = [
        archive.cached_reference_text(
            "https://example.org/pb.zip", tmp_path, "pb.dat", "folder/passband.dat", fake_fetch
        )
        for _ in range(2)
    ]
    assert texts == [PASSBAND_TEXT, PASSBAND_TEXT]
    assert calls == ["https://example.org/pb.zip"]


def test_download_refuses_plain_http() -> None:
    with pytest.raises(ValueError, match="https"):
        archive.download("http://example.org/file")


def test_cli_prints_color_slope_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fake_download(url: str) -> bytes:
        if url == archive.GAIA_PASSBANDS_URL:
            return zipped(archive.GAIA_PASSBANDS_MEMBER, PASSBAND_TEXT)
        return DRAINE_TEXT.encode()

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "download", fake_download)
    assert cli.main(["mie-color-slope", "--temperature", "3000", "--tolerance", "0.05"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].split() == ["radius_um", "T=3000"]
    assert len(lines) == 2 + 37
    assert lines[-1].startswith("10.0000")
    assert lines[-1].endswith("grey")


def test_narrow_size_distribution_matches_single_size() -> None:
    bp, rp = narrow_band(0.5), narrow_band(0.8)
    single = mie.color_slope(0.3, lambda _: CONSTANT_INDEX, bp, rp, 3000.0)
    narrow = mie.size_distribution_color_slopes(
        [0.3], lambda _: CONSTANT_INDEX, bp, rp, 3000.0, min_radius_micron=0.2999
    )
    assert narrow[0] == pytest.approx(single, rel=1e-3)


def test_tiny_grain_distribution_keeps_the_rayleigh_ratio() -> None:
    slopes = mie.size_distribution_color_slopes(
        [0.002],
        lambda _: CONSTANT_INDEX,
        narrow_band(0.5),
        narrow_band(0.8),
        3000.0,
        min_radius_micron=0.0005,
    )
    assert slopes[0] == pytest.approx(0.8 / 0.5, rel=0.01)


def test_size_distribution_rejects_inverted_bounds() -> None:
    with pytest.raises(ValueError, match="maximum radius"):
        mie.size_distribution_color_slopes(
            [0.001], lambda _: CONSTANT_INDEX, narrow_band(0.5), narrow_band(0.8), 3000.0
        )


def test_cli_prints_size_distribution_tables(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fake_download(url: str) -> bytes:
        if url == archive.GAIA_PASSBANDS_URL:
            return zipped(archive.GAIA_PASSBANDS_MEMBER, PASSBAND_TEXT)
        return DRAINE_TEXT.encode()

    monkeypatch.setenv("DSS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(archive, "download", fake_download)
    command = ["mie-color-slope", "--size-distribution", "--temperature", "3000"]
    assert cli.main(command) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].startswith("dn/da ~ a^-3.5, from a_min = 0.005 um")
    assert lines[2].split() == ["a_max_um", "T=3000"]
    assert lines[12].startswith("dn/da ~ a^-3.5, up to a_max = 10.0 um")
    assert len(lines) == 1 + 2 + 9 + 2 + 8
