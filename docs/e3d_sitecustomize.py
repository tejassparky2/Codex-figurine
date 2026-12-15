# figurines (2026-12-05): render OpenGL (moderngl) on the NVIDIA RTX 3050 instead of the Intel UHD iGPU.
# Optimus ignores the Windows per-app GPU preference for OpenGL; this NVIDIA shim variable forces the dGPU.
# It must be set before the OpenGL driver loads, so it is set first, at interpreter start.
import os
os.environ.setdefault("SHIM_MCCOMPAT", "0x800000001")

# Windows shim for the Codex-figurine repo (2026-11-18): its renderers call
# moderngl.create_standalone_context(backend='egl'), which only exists on Linux.
# On Windows, drop the backend argument so moderngl uses its native WGL context.
import sys
if sys.platform == "win32":
    try:
        import moderngl as _mgl
        _orig = _mgl.create_standalone_context
        def _ctx(*a, **k):
            if k.get("backend") == "egl":
                k.pop("backend")
            return _orig(*a, **k)
        _mgl.create_standalone_context = _ctx
    except Exception:
        pass

# figurines (2026-12-15): working meshes are packed by scripts/npz_store.py (x.npz -> x.npz.packed.json + a
# de-duplicated store). Patch numpy.load lazily (when numpy is first imported) so np.load("x.npz") on a packed
# file restores it first. Any failure leaves numpy untouched.
try:
    import importlib.abc as _iabc, importlib.util as _iutil

    def _npz_patch(np_mod):
        _orig_load = np_mod.load

        def load(file, *a, **k):
            try:
                if isinstance(file, (str, os.PathLike)):
                    p = os.fspath(file)
                    if not os.path.exists(p) and os.path.exists(p + ".packed.json"):
                        import importlib.util as _u
                        spec = _u.spec_from_file_location(
                            "_npz_store", r"C:\Users\tejas\Documents\figurines\scripts\npz_store.py")
                        m = _u.module_from_spec(spec); spec.loader.exec_module(m)
                        m.unpack_file(p)
            except Exception as e:  # noqa
                print("npz_store auto-restore failed:", e, file=sys.stderr)
            return _orig_load(file, *a, **k)

        load.__doc__ = _orig_load.__doc__
        np_mod.load = load

    class _NpzHook(_iabc.MetaPathFinder):
        def find_spec(self, name, path=None, target=None):
            if name != "numpy":
                return None
            try:
                sys.meta_path.remove(self)
            except ValueError:
                pass
            spec = _iutil.find_spec("numpy")
            if spec is None or spec.loader is None:
                return spec
            _orig_exec = spec.loader.exec_module

            def exec_module(mod):
                _orig_exec(mod)
                try:
                    _npz_patch(mod)
                except Exception:
                    pass
            spec.loader.exec_module = exec_module
            return spec

    if "numpy" in sys.modules:
        _npz_patch(sys.modules["numpy"])
    else:
        sys.meta_path.insert(0, _NpzHook())
except Exception:
    pass
