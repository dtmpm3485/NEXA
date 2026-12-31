CXXFLAGS ?= -std=c++17 -O3 -Wall -Wextra
nexa: console.hpp modern.hpp reach.hpp identifiers.hpp syntax.hpp classes.hpp cli.hpp modules.hpp jit.hpp simplify.hpp nexa.cpp runtime.hpp embedded.hpp
	$(CXX) $(CXXFLAGS) nexa.cpp -pthread -ldl -o nexa
embedded.hpp: runtime.hpp tasks.hpp convenience.hpp
	(echo 'const char embedded[]=R"NEXA('; tail -n +2 runtime.hpp; echo ')NEXA";') > embedded.hpp
	(echo 'const char taskSource[]=R"TASKS('; tail -n +2 convenience.hpp; tail -n +2 tasks.hpp; echo ')TASKS";') >> embedded.hpp
test: nexa
	python3 test.py

.PHONY: release
release:
	$(MAKE) -B nexa CXXFLAGS="-std=c++17 -Os -flto -fno-rtti -Wall -Wextra"

.PHONY: test-all
test-all: test
	python3 modules_test.py
	python3 packages_test.py
	python3 manager_test.py
	python3 git_test.py
	python3 library_test.py
	python3 differential.py
	python3 hot.py
	python3 task_test.py
	python3 features_test.py
	python3 syntax_test.py
	python3 convenience_test.py
	python3 radix_test.py
	python3 release_test.py
	python3 optimization_test.py
	python3 modern_test.py
	python3 extras_test.py
	python3 pipe_test.py
