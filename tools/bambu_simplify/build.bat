@echo off
rem Build bambu_simplify.exe with MSVC Build Tools 2022 (x64).  Vendor files are compiled unchanged.
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul
cd /d %~dp0
cl /nologo /O2 /EHsc /std:c++17 /DNDEBUG /MP /Ishim /Ivendor\libslic3r /Ithird_party\eigen-3.4.0 main.cpp vendor\libslic3r\QuadricEdgeCollapse.cpp /Fe:bambu_simplify.exe
