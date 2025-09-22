# Investing

This repository provides a minimal C project layout with dedicated source and build directories.

## Project structure

```
.
├── Makefile
├── README.md
├── build/          # Generated build artifacts (created by `make`)
├── src/
│   └── main.c      # Sample program entry point
└── .gitignore      # Excludes the build output directory
```

## Building

To build the sample application run:

```bash
make
```

The resulting binary will be written to `build/investing`. The `build/` directory is ignored by git so that binaries are not committed.

## Running

After building, execute the binary with:

```bash
./build/investing
```

This prints a confirmation message showing that the build artifacts and source layout are functioning.
