
CC = cc
CFlags = -Werror -Wextra -Wall

SRC =

install:

run:

debug:

clean:
	rm -rf __pycache__ .mypy_cache

lint:
	flake8 . & mypy . --warn-return-any \
	--warn-unused-ignores --ignore-missing-imports \
	--disallow-untyped-defs \
	--check-untyped-defs

lint-strict:
	flake8 . & mypy . --strict