# Build notes

Run from the package root. Linux x86_64 uses GCC 14 and make release. Android uses NDK r27c on Linux with ANDROID_NDK_ROOT set. Build the supplied ports only in a new output directory.

    make release
    sh ports/android.sh
    python3 ports/windows.py ../nexa-win /absolute/path/to/zig
    zig c++ -target aarch64-linux-gnu.2.31 -std=c++17 -Os -fno-rtti -s nexa.cpp -pthread -ldl -o nexa-linux-arm64
    zig c++ -target aarch64-macos.13.0 -std=c++17 -Os -fno-rtti -s nexa.cpp -pthread -o nexa-macos-arm64
    zig c++ -target x86_64-macos.13.0 -std=c++17 -Os -fno-rtti -s nexa.cpp -pthread -o nexa-macos-x64

Zig 0.14.1 was used for those cross builds. For Windows, copy nexa.exe from the generated directory next to tools and registry. The Windows build command uses MinGW-w64 directly without the Python build cache.

For the mobile build, use Emscripten 3.1.64 with em++ on PATH, then run the commands below. The optional UI tests use Playwright and its matching browsers.

    python3 mobile/compile.py
    python3 mobile/render.py
    python3 mobile/test.py
    python3 mobile/test.py webkit

For library and developer tests use make test-all. Optional extra tests need the modules listed by nexa extras. Run python3 extras_test.py --full and python3 web_test.py on Linux. Rebuild the editor extension with python3 editor/build.py and test completion fixtures with node editor/test.js.
