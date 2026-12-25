@echo off
rem Builds the host code generator (sdk\out\win-amd64\rexglue.exe) from the port's SDK.
call "%~dp0pc_env.bat" || exit /b 1
if not exist "%~dp0..\sdk\out\host\CMakeCache.txt" (
  cmake -S "%~dp0..\sdk" -B "%~dp0..\sdk\out\host" -G Ninja -DCMAKE_BUILD_TYPE=Release %REX_CMAKE_COMPILERS% -DREXGLUE_ENABLE_TRACY=OFF || exit /b 1
)
cmake --build "%~dp0..\sdk\out\host" --target rexglue -j 12
