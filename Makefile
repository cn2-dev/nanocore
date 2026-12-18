CC := gcc
CFLAGS := -std=c11 -O2 -Wall -Wextra -Werror -pedantic -fPIC -Icore/include
LDFLAGS := -shared
PYTHON := python3

ifeq ($(OS),Windows_NT)
	LIB_EXT := dll
	EXE_EXT := .exe
else
	LIB_EXT := so
	EXE_EXT :=
	LDFLAGS += -lrt
endif

SRCS := core/src/mem_governor.c core/src/mmap_ring.c core/src/usage_meter.c core/src/supervisor.c
LIB := build/libnanocore.$(LIB_EXT)
TEST_BIN := build/test_core$(EXE_EXT)

.PHONY: all clean verify

all: $(LIB) $(TEST_BIN)

build:
	mkdir -p build

$(LIB): $(SRCS) | build
	$(CC) $(CFLAGS) $(SRCS) $(LDFLAGS) -o $@

$(TEST_BIN): tests/test_core.c $(SRCS) | build
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -pedantic -Icore/include tests/test_core.c $(SRCS) -o $@ $(if $(filter-out Windows_NT,$(OS)),-lrt,)

verify: $(LIB) $(TEST_BIN)
	./$(TEST_BIN)
	PYTHONPATH=sdk NANOCORE_LIB_PATH=$(CURDIR)/$(LIB) $(PYTHON) -m unittest discover -s tests -p "test_*.py" -v

clean:
	rm -rf build
