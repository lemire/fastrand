import sys
import threading

import pytest

import fastrand


def test_pcg32_ranges():
    for _ in range(10000):
        assert 0 <= fastrand.pcg32bounded(1001) < 1001
        assert 100 <= fastrand.pcg32randint(100, 1000) <= 1000
        assert 0 <= fastrand.pcg32() < 2**32
        assert 0.0 <= fastrand.pcg32_uniform() < 1.0


def test_pcg32_seed_is_reproducible():
    fastrand.pcg32_seed(42)
    a = [fastrand.pcg32() for _ in range(10)]
    fastrand.pcg32_seed(42)
    b = [fastrand.pcg32() for _ in range(10)]
    assert a == b


def test_xorshift128plus():
    for _ in range(10000):
        assert 0 <= fastrand.xorshift128plus() < 2**64
        assert 0.0 <= fastrand.xorshift128plus_uniform() < 1.0
    if fastrand.SIXTYFOUR:
        for _ in range(10000):
            assert 0 <= fastrand.xorshift128plusbounded(1001) < 1001
            assert 100 <= fastrand.xorshift128plusrandint(100, 1000) <= 1000


@pytest.mark.skipif(sys.platform == "emscripten", reason="no threads under Pyodide")
def test_threads():
    errors = []

    def work():
        try:
            for _ in range(20000):
                assert 0 <= fastrand.pcg32bounded(1000) < 1000
                assert 0 <= fastrand.xorshift128plus() < 2**64
        except Exception as e:  # pragma: no cover
            errors.append(e)

    threads = [threading.Thread(target=work) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors


def test_gil_stays_disabled():
    # On free-threaded builds, importing fastrand must not re-enable the GIL.
    if hasattr(sys, "_is_gil_enabled") and "t" in getattr(sys, "abiflags", ""):
        assert not sys._is_gil_enabled()


def test_package_exports_extension():
    # fastrand re-exports the public names of its extension module.
    from fastrand import _fastrand

    public = {name for name in dir(_fastrand) if not name.startswith("_")}
    assert public <= set(dir(fastrand))
    assert ("xorshift128plusbounded" in public) == bool(fastrand.SIXTYFOUR)


RANDINTS = ["pcg32randint"] + (["xorshift128plusrandint"] if fastrand.SIXTYFOUR else [])


@pytest.mark.parametrize("name", RANDINTS)
@pytest.mark.parametrize("args", [(), (5,), (1, 2, 3)])
def test_randint_argument_count(name, args):
    # Used to read past the arguments (and crash) with fewer than two.
    with pytest.raises(TypeError, match="expected 2 arguments"):
        getattr(fastrand, name)(*args)


@pytest.mark.parametrize(
    "call",
    [
        lambda: fastrand.pcg32bounded(0),
        lambda: fastrand.pcg32bounded(2**32),
        lambda: fastrand.pcg32bounded("10"),
        lambda: fastrand.pcg32randint(10, 5),
        lambda: fastrand.pcg32randint(0, 2**32),
        lambda: fastrand.pcg32randint("a", 5),
    ]
    + (
        [
            lambda: fastrand.xorshift128plusbounded(-1),
            lambda: fastrand.xorshift128plusrandint(10, 5),
            lambda: fastrand.xorshift128plusrandint(0, 2**64 - 1),
        ]
        if fastrand.SIXTYFOUR
        else []
    ),
)
def test_invalid_arguments_raise_value_error(call):
    # Used to raise SystemError ("returned a result with an exception set").
    with pytest.raises(ValueError):
        call()


@pytest.mark.parametrize(
    "name", ["pcg32inc", "pcg32_seed", "xorshift128plus_seed1", "xorshift128plus_seed2"]
)
def test_seed_rejects_non_integers(name):
    with pytest.raises(TypeError):
        getattr(fastrand, name)("42")
    getattr(fastrand, name)(-1)  # any integer is accepted, modulo 2**64
