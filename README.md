# FastKML

A Python library for reading, writing and manipulating KML files.

<!-- inclusion-marker-do-not-remove -->

## Introduction

KML is an XML geospatial data format and an [OGC](https://www.ogc.org/standard/kml/) standard that deserves a canonical python implementation.

Fastkml is a library to read, write and manipulate KML files.
It aims to keep it simple and fast (using [lxml](https://pypi.python.org/pypi/lxml) if available).
Fast refers to the time you spend to write and read KML files as well as the time you spend to get acquainted to the library or to create KML objects.
It aims to provide all of the functionality that KML clients such as [Marble](https://marble.kde.org/), [NASA WorldWind](https://github.com/NASAWorldWind), [Cesium JS](https://cesium.com/), [OpenLayers](https://openlayers.org/), [Google Maps](http://maps.google.com/), and [Google Earth](http://earth.google.com/) support.

For more details about the KML Specification, check out the [KML Reference](https://developers.google.com/kml/documentation/kmlreference) on the Google developers site.

## Features

- **Simple and fast**: Easy-to-use API with fast performance
- **Geometry support**: Handles geometries as [pygeoif](https://pypi.python.org/pypi/pygeoif/) objects, compatible with any geometry that implements the `__geo_interface__` protocol, such as [shapely](https://shapely.readthedocs.io/)
- **Cross-platform compatibility**: Tested on [CPython](https://python.org), [PyPy](https://www.pypy.org/) and [GraalPy](https://www.graalvm.org/python/)
- **Python 3.11+**: Works on alternative Python implementations that support Python *>=3.11*

## Status

**Quality Assurance:**

[![Test](https://github.com/cleder/fastkml/actions/workflows/run-all-tests.yml/badge.svg?branch=main)](https://github.com/cleder/fastkml/actions/workflows/run-all-tests.yml) [![Tested with Hypothesis](https://img.shields.io/badge/hypothesis-tested-brightgreen.svg)](https://hypothesis.readthedocs.io) [![codecov.io](https://codecov.io/gh/cleder/fastkml/branch/main/graph/badge.svg?token=VIuhPHq0ow)](http://codecov.io/github/cleder/fastkml?branch=main) [![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff) [![ty](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ty/main/assets/badge/v0.json)](https://github.com/astral-sh/ty) [![Pyrefly](https://img.shields.io/badge/type_checker-pyrefly-blue)](https://pyrefly.org/) [![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://github.com/pre-commit/pre-commit)

**Package Information:**

[![Latest PyPI version](https://img.shields.io/pypi/v/fastkml.svg)](https://pypi.python.org/pypi/fastkml) [![Conda-Forge](https://img.shields.io/conda/vn/conda-forge/fastkml.svg)](https://anaconda.org/conda-forge/fastkml) [![Development Status](https://img.shields.io/pypi/status/fastkml.svg)](https://pypi.python.org/pypi/fastkml/) [![LGPL - License](https://img.shields.io/pypi/l/fastkml)](https://www.gnu.org/licenses/lgpl-3.0.en.html) [![Supported Python versions](https://img.shields.io/pypi/pyversions/fastkml.svg)](https://pypi.python.org/pypi/fastkml/) [![Supported Python implementations](https://img.shields.io/pypi/implementation/fastkml.svg)](https://pypi.python.org/pypi/fastkml/) [![Libraries.io dependency status for latest release](https://img.shields.io/librariesio/release/pypi/fastkml)](https://libraries.io/pypi/fastkml) [![Downloads](https://static.pepy.tech/badge/fastkml/month)](https://pepy.tech/project/fastkml)

**Documentation & Community:**

[![Documentation](https://readthedocs.org/projects/fastkml/badge/)](https://fastkml.readthedocs.org/) [![Statistics from OpenHub](https://www.openhub.net/p/fastkml/widgets/project_thin_badge.gif)](https://www.openhub.net/p/fastkml)

## Installation

### Basic Installation

Add FastKML to your project by installing it from PyPI.
You can install it using uv, pip, or conda.

```bash
uv add fastkml
```

This will install FastKML with all required dependencies.

### With Optional Dependencies

For enhanced performance, install with lxml:

```bash
uv add "fastkml[lxml]"
```

Alternatively, [pyuppsala](https://pypi.python.org/pypi/pyuppsala) (a pure-Rust, memory-safe XML library) can be used in place of lxml:

```bash
uv add "fastkml[pyuppsala]"
```

### Using pip

```bash
pip install fastkml
```

### Using Conda

You can also install FastKML using conda-forge:

```bash
conda install -c conda-forge fastkml
```

## Requirements

### Required Dependencies

- [pygeoif](https://pypi.python.org/pypi/pygeoif/) - For geometry handling
- [arrow](https://pypi.python.org/pypi/arrow) - For date and time processing

### Optional Dependencies

- [lxml](https://pypi.python.org/pypi/lxml) - For improved XML parsing performance (recommended)
- [pyuppsala](https://pypi.python.org/pypi/pyuppsala) - A pure-Rust, memory-safe alternative to lxml

## Documentation

You can find all of the documentation for FastKML at [fastkml.readthedocs.org](https://fastkml.readthedocs.org).
If you find something that is missing, please submit a pull request on [GitHub](https://github.com/cleder/fastkml) with the improvement.

## Limitations

FastKML does not model every element of the KML specification -- for example `xal:AddressDetails` and the `<kml>` root's arbitrary `hint` attribute are not currently supported.

Please submit a PR with the features you'd like to see implemented.

## Contributing

We welcome contributions!
Please check out our [contributing guide](https://fastkml.readthedocs.io/en/latest/contributing.html) for guidelines on how to contribute.
