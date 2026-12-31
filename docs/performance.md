# Performance

Measurements taken on 29 December 2026, and what still needs measuring.
They come from a single machine, so compare the ratios rather than the absolute times.

## Summary

- The standard library backend writes KML through fastkml at least as fast as `lxml` or `pyuppsala`, at both document sizes measured.
- It also parses faster than `lxml` at both sizes.
  Against `pyuppsala` it is a little faster on the large document and a little slower on the small one.
- `lxml` is the default when it is installed, and it is the slowest of the three at parsing through fastkml.
- The other backends are worth installing for what they can do: schema validation, and pretty-printed output.
- Hypothesis tests account for almost all of the run time of the test suite.

## Backends

Setup: Intel Core i7-1185G7, Python 3.14, `lxml` 6.2.1, `pyuppsala` 0.13.3.
Times are in milliseconds, the median of 7 runs.
`fastkml write` has pretty printing off.

### 5000 point placemarks and one long line string (858 KiB)

| Operation        | stdlib | lxml  | pyuppsala |
| ---------------- | -----: | ----: | --------: |
| fastkml parse    |  279.9 | 505.7 |     289.0 |
| fastkml write    |  158.4 | 164.6 |     262.5 |
| fastkml validate |    n/a | 177.5 |     271.7 |
| raw XML parse    |   17.7 |   5.5 |       0.7 |
| raw XML write    |   23.7 |   2.4 |       1.1 |

### `examples/KML_Samples.kml` (35 KiB)

| Operation        | stdlib | lxml | pyuppsala |
| ---------------- | -----: | ---: | --------: |
| fastkml parse    |   4.68 | 8.08 |      4.39 |
| fastkml write    |   3.99 | 4.14 |      6.17 |
| fastkml validate |    n/a | 5.03 |      7.37 |
| raw XML parse    |   0.59 | 0.22 |      0.03 |
| raw XML write    |   0.70 | 0.10 |      0.04 |

Parsing with the XML library alone takes about 1% of the fastkml parse time with `lxml` and 6% with the standard library for the large document, and about 3% and 13% for the small one.
A faster XML parser therefore makes little difference to fastkml.

To use the standard library while `lxml` is installed:

```python
import xml.etree.ElementTree as ET

from fastkml import config

config.set_etree_implementation(ET)
config.set_default_namespaces()
```

### Reproducing the numbers

Run this from the root of the repository, with `lxml` and `pyuppsala` installed.

```python
import pathlib
import statistics
import time
import xml.etree.ElementTree as ET

import lxml.etree
import pyuppsala.etree

from fastkml import config
from fastkml import kml


def large_document(placemarks=5000, vertices=20000):
    points = "".join(
        f"<Placemark id='p{i}'><name>n{i}</name><description>d{i}</description>"
        f"<Point><coordinates>{i % 180}.5,{i % 90}.25,10</coordinates></Point>"
        "</Placemark>"
        for i in range(placemarks)
    )
    line = " ".join(f"{i % 360 - 180},{i % 180 - 90},0" for i in range(vertices))
    return (
        "<kml xmlns='http://www.opengis.net/kml/2.2'><Document>"
        f"{points}<Placemark><LineString><coordinates>{line}</coordinates>"
        "</LineString></Placemark></Document></kml>"
    ).encode()


def milliseconds(function, number):
    start = time.perf_counter()
    for _ in range(number):
        function()
    return (time.perf_counter() - start) / number * 1000


documents = {
    "large": (large_document(), 3),
    "KML_Samples": (pathlib.Path("examples/KML_Samples.kml").read_bytes(), 30),
}
backends = {"stdlib": ET, "lxml": lxml.etree, "pyuppsala": pyuppsala.etree}

for title, (data, number) in documents.items():
    results = {}
    for _ in range(7):
        # Alternate the backends, so that a slow spell affects all of them.
        for name, module in backends.items():
            config.set_etree_implementation(module)
            config.set_default_namespaces()
            document = kml.KML.from_string(data)
            root = module.fromstring(data)
            operations = {
                "fastkml parse": lambda: kml.KML.from_string(data),
                "fastkml write": lambda: document.to_string(prettyprint=False),
                "raw XML parse": lambda: module.fromstring(data),
                "raw XML write": lambda: module.tostring(root),
            }
            if name != "stdlib":
                operations["fastkml validate"] = document.validate
            for operation, function in operations.items():
                results.setdefault((operation, name), []).append(
                    milliseconds(function, number),
                )
    print(title)
    for (operation, name), values in sorted(results.items()):
        print(f"  {operation:18}{name:11}{statistics.median(values):9.2f}")
```

## Test suite

### Backends under Hypothesis

Python 3.14 with `--hypothesis-seed=1` and the `CI` environment variable unset, because a derandomised run ignores the seed.
The 96 Hypothesis tests of each backend received identical inputs (9600 examples each).
Median of 3 runs:

| Tests                             | stdlib | lxml   | pyuppsala |
| --------------------------------- | -----: | -----: | --------: |
| 96 Hypothesis tests per backend   |    n/a | 73.0 s |    73.6 s |
| 790 other tests common to all     | 0.42 s | 0.46 s |    0.44 s |

Hypothesis tests take about 147 of the 148 seconds.

### Coverage and parallel runs

The whole suite, one run each, so differences of about 15 seconds are noise:

| Run                        | Python 3.11 | Python 3.14 |
| -------------------------- | ----------: | ----------: |
| Without coverage           |       141 s |       159 s |
| With coverage              |       326 s |       144 s |
| `-n 4`, without coverage   |       129 s |        99 s |
| `-n 4`, with coverage      |       266 s |        99 s |

`-n 4` runs the tests on 4 processes with `pytest-xdist`.

### CI

[Pull request 634](https://github.com/cleder/fastkml/pull/634) measures coverage and runs the Hypothesis tests only in the Python 3.14 `lxml` job.
Times of the test step:

| Job                       | Before    | After     |
| ------------------------- | --------: | --------: |
| `lxml`, Python 3.14       | 117–215 s | 152–210 s |
| `lxml`, other versions    | 226–398 s |     5–9 s |
| `pyuppsala`               |  52–117 s |     3–6 s |

Runner speed varies a lot, by a factor of almost two within one job, so a single CI run cannot show a small change.

## To be measured next

- Profile fastkml parsing with `lxml`, to find out why it takes about 1.8 times as long as with the standard library.
- Parsing followed by a walk over every object, to check whether the very low raw parse time of `pyuppsala` is due to work being deferred.
- Peak memory use for each backend.
- Larger documents (10 MB and more), and other content: polygons, styles, extended data and `gx:Track`.
- Other interpreters, in particular Python 3.11 and PyPy.
- Where the time of a Hypothesis test goes: generating the input, writing, parsing, validating or evaluating the `repr`.
- `pytest-xdist` in CI, and why it gains so little on Python 3.11.
