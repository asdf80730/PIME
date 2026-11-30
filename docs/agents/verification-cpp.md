# Verifying the C++ and NSIS layers

- **C++ pure helpers** — `PIMETextService/JsonUtils.h` and
  `CompositionCursor.h` have no Windows dependencies, so they are testable here:
  - `JsonUtils`: host g++ links the vendored gtest:
    `g++ -std=c++17 -pthread -I PIMETextService -I json/single_include -I libIME2/lib/googletest-release-1.10.0/googletest/include -I libIME2/lib/googletest-release-1.10.0/googletest tests/json_utils_test.cpp libIME2/lib/googletest-release-1.10.0/googletest/src/gtest-all.cc libIME2/lib/googletest-release-1.10.0/googletest/src/gtest_main.cc -o /tmp/json_utils_test && /tmp/json_utils_test`
    (6 tests).
  - `CompositionCursor`: Linux `wchar_t` is 32-bit while the helper indexes a
    Windows UTF-16 buffer, so build it for Windows and run under Wine:
    `i686-w64-mingw32-g++ -std=c++17 -static -I PIMETextService tests/composition_cursor_test.cpp -o /tmp/composition_cursor_test.exe && wine /tmp/composition_cursor_test.exe`
    (needs `g++-mingw-w64-i686`).
  - `ImeProfileGuids`: reads only `std::string` and nlohmann/json, so a host
    g++ build runs it:
    `g++ -std=c++17 -O1 -static -I PIMETextService -I json/single_include tests/ime_profile_guids_test.cpp -o /tmp/ime_profile_guids_test && /tmp/ime_profile_guids_test`
  - per-monitor DPI (`DpiUtils.h`): the helper calls user32 directly
    (`GetDpiForWindow`/`GetDeviceCaps`), so the cross-built exe runs under
    Wine, like the cursor test:
    `i686-w64-mingw32-g++ -std=c++17 -O1 -static -I PIMETextService tests/dpi_helper_test.cpp -o /tmp/dpi_helper_test.exe -luser32 -lgdi32 && WINEDEBUG=-all wine /tmp/dpi_helper_test.exe`
  - UI color mapping (`UIColors.h`): the mapping reads only nlohmann/json, so
    a host g++ build runs it:
    `g++ -std=c++17 -O1 -static -I PIMETextService -I json/single_include tests/ui_colors_test.cpp -o /tmp/ui_colors_test && /tmp/ui_colors_test`

- **C++ text service** — cannot build or run here: the root `CMakeLists.txt` uses
  MSVC flags (`/MT`, `/D_UNICODE`), TSF needs a Windows host, and running `cmake`
  on Linux proves nothing. `PIMEClient` has no headless seam either: a `Client`
  needs a `TextService`, the `libIME2_static` link and a live `PIMELauncher` pipe,
  so the `.scratch` desktop instruments in `docs/agents/verification-windows.md`
  are its regression seam, not a gtest
  beside the pure helpers. The NSIS installer is not in that group: Debian's
  `makensis` is 3.08, the same version `build-and-sign.yaml` pins, and it
  preprocesses and assembles `installer/installer.nsi` in full, vendored
  plugins included. The only failures are `File` directives whose Windows
  build output is absent. The narrow invocation is `makensis -V1
  installer/installer.nsi` run from the scratch staging root **without**
  `/NOCD`: makensis then chdirs to the script's own directory, which is what
  the script's relative `!addincludedir "StdUtils.2015-11-16\Include"` and
  its `..\` `File` paths resolve against; with `/NOCD` both resolve against
  the shell's CWD instead and the include is reported missing
  (`!include: could not find: "StdUtils.nsh"`). The vendored Windows build
  (`tests/run_windows_tool.sh` with `PIME_TOOLS` pointed at the main
  checkout's `.tools` from a linked worktree) is the same version and runs
  the same way. `tests/run_local_tests.sh` therefore copies
  `installer/` plus `version.txt`, `LGPL-2.0.txt`, `PSF.txt` and `LICENSE.txt`
  into a temp directory, rewrites each `File ` to `File /nonfatal`, and compiles, so a
  broken script, include or LogicLib block fails locally. That rewrite also
  silences the zero-match class, so `tests/check_nsi_file_globs.sh` runs the
  strict form on both boxes: every `File` directive must reach at least one
  path, a `.gitignore`d path counts as `build.bat` output, and a miss names its
  own line. What that does not
  prove: packaging and signing, plugin behaviour at install time, and the
  payload, since the installer packages the JavaScript input methods
  `build.bat` generates (`node/input_methods/McBopomofo`, `McFoxim`,
  `McTabim`, and `emojime/dist`). Windows CI (`windows-2025`) remains the
  check for those.


The C++/TSF text service and the NSIS installer build here as well, in two
scripts that are not part of the everyday run because they are slow:

```
bash tests/build_windows_artifacts.sh    # text service (x86/x64/ARM64) + launcher
bash tests/build_windows_installer.sh     # the NSIS installer
```

`build_windows_artifacts.sh` ends by loading the ARM64X forwarder from an
ARM64 process and from an emulated x64 process, and checks that each one
reaches its own backend. What still needs Windows CI is the signed installer
and the text service running inside a live TSF host.

`docs/agents/windows-toolchain.md` has the pinned versions and why each one
(Go 1.25 for `GOARCH=386`, the GNU Rust host, and so on), plus the PATH
helpers for running the tools by hand.


