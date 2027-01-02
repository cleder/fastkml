# Changelog

## 1.6.0 (unreleased)

- Raise `ValueError` for non-string values passed to relaxed enums, including KML date resolutions (#647).
  Error messages now quote unknown strings and preserve their original case.
- Accept KML strings such as `"absolute"` for `altitude_mode` and reject unknown values at construction (#648).
- Accept KML resolution strings such as `"date"` in `KmlDateTime` and reject unknown values (#643).
- Keep an `IconStyle` without an `Icon` when it sets a scale, heading, color, color mode or hot spot.
- Preserve the time and time zone when calling `adjust_date_to_resolution()` without a resolution.
- Reject coordinates which do not make a valid geometry when parsing with `strict=True`, the default (#618).
  A file which parsed before can now raise `KMLParseError`: a `LineString` with one point, a `LinearRing` with fewer than four points once closed, a `Point` with more than one tuple, tuples which do not all have two or all have three values, and `inf`.
  `nan` is still accepted.
  Neither such a point nor a repeat of the one before counts towards the minimum, so a `LineString` of `1,1 1,1` is too short.
  Empty `coordinates` are still accepted.
  With `strict=False` a short `LineString` or `LinearRing` is kept, and the other coordinates are left out.
- A `Point`, `LineString`, `LinearRing` or `Polygon` whose coordinates do not form a geometry is equal to nothing, and `repr` shows the coordinates of a line or boundary instead of its `geometry`.
  A `Polygon` without a usable outer boundary writes no inner boundaries.
- Only parsing checks the number of points, so what is written is not always accepted with `strict=True`: a short line or ring kept with `strict=False`, or built in code, is written as it is (#618).
  Writing a `LineString` whose tuples mix two and three values now raises `KMLWriteError`.
- Fix a `TypeError` when reading the geometry of a `LineString`, `LinearRing` or `Polygon` whose coordinates include a point with a single value.
  Parsing a `Placemark` with such a geometry failed too.
  The geometry is `None`, as for a `Point`, and is left out when the feature is written.
  A `Polygon` with such an inner boundary keeps its geometry, and only that boundary is left out.
- A `TypeError` raised while parsing or validating a file is no longer caught by `KML.parse`, which then parsed the file again without validating it.
  With the standard library, `parse_and_validate` returns the root element instead of raising a `TypeError`.
  The default namespace of the `kml` element is declared for every backend whose elements have an `nsmap`, so a `nsmap` attribute is no longer written by the standard library under another name.
- Writing a string with a character which XML does not allow, such as `U+0001` or `U+FFFE`, raises `KMLWriteError` with every backend (#621).
  lxml and pyuppsala raised a `ValueError`, and the standard library wrote a document which could not be read.
- A `gx:Track` keeps sparse data instead of dropping or zeroing it (#600).
  A position with an empty `gx:coord` is kept, with `TrackItem.coord` and its entry in `Track.coords` set to `None`.
  An empty or missing `gx:angles` gives `None` instead of zero angles, as do NaN angles and empty tuples passed to the constructor, and no `gx:angles` are written for a track without angles.
  Code which expects a `Point` or an angle for every position needs to be changed.
- A `MultiGeometry` is true if any of its geometries is, instead of if it has a `geometry`, so that one holding only a track without coordinates is written.
- Add `TrackItem.coord_values` and `TrackItem.angle_values`, the numbers of a coordinate and an angle, or `None`.
- `Track.angles` has one entry per position, instead of leaving out items without an angle (#599).
- The tests no longer fail on slow machines: the Hypothesis tests have no deadline (#491).
- Remove the unused helpers `xml_subelement_list_multi_ns_kwarg`, `datetime_subelement_list_kwarg`, `coords_subelement_list`, `coords_subelement_list_kwarg` and `get_coord_args`.
  Code which imports them needs its own copy.
- Write a date-time in UTC if its offset has seconds or is over 14 hours, as local mean time can be.
  Before, such a value could not be read again, or was not valid KML.
  Close to year 1 or 9999, where UTC is out of range, an offset of 14 hours is used instead.
  Thanks to [zzylos](https://github.com/zzylos) for suggesting this.
- Parsing keeps the order of the file for the features of a `Folder` or `Document`, the geometries of a `MultiGeometry` and the styles of a feature, instead of grouping them by type.
  Code which relies on the grouped order of `features`, `geoms` or `styles` needs to be changed.
- Fix an `OverflowError` when comparing date-times whose UTC value is before year 1 or after year 9999.
- Raise `ValueError` instead of `OverflowError` for `9999-12-31T24:00:00` in `KmlDateTime.parse`, so that it is handled like other invalid dates (#594).
- Keep leading zeros in years before 1000 when writing year and year-month values, so that `0001` and `0999-03` can be read back.
- Ignore whitespace around `when` values in a `gx:Track`.
  Indented values were a parse error, or were dropped with `strict=False`.
- Fix a `ScreenOverlay` directly under `<kml>` being dropped when parsed.
- Fix a `gx:SimpleArrayData` in a `Change` element being dropped when parsed.
- An invalid integer attribute, such as `length="abc"` in an `atom:link` or `maxLines` in a `Snippet`, is a parse error (`KMLParseError`) instead of a `ValueError`, or is left out with `strict=False`.
- Ignore whitespace around numeric and enum attributes, and treat blank ones as absent.
- A `gx:Track` with different numbers of `when` and `gx:coord` elements is a parse error, or with `strict=False` is matched by position, instead of raising a `ValueError` or mispairing them (#593).
  Spare empty elements count too, so a file with a trailing empty `gx:coord` is now rejected with `strict=True` (#619).
- A number of `gx:angles` elements which differs from the number of `when` elements, and an empty `when`, are parse errors in a `gx:Track` (#619).
- Fix a `TypeError` when a `gx:angles` element holds more than three values: it is now reported as a parse error, or treated as missing with `strict=False`.
- Fix empty or invalid `gx:angles` elements being skipped, which moved later angles to earlier track points.
- Fix `TypeError` and `ValueError` for empty or invalid `gx:coord` elements in a `gx:Track`: an empty one means no data (#600), invalid values are a parse error, or with `strict=False` the position is left out.
- Convert the documentation to Markdown, rendered with MyST-Parser.
- Add a copy button to the code blocks in the documentation.
- Fix `ExtendedData` being dropped when it holds only custom elements added through the registry, and document how to add them (#77).
- Reject a day without a month, such as `2020--31`, in `KmlDateTime.parse`, and leave out the position of an invalid `when` when a `gx:Track` is parsed with `strict=False`.
- Leave out the position of an empty `when` in a `gx:Track` parsed with `strict=False` instead of raising a `ValueError`.
- Fix a `gx:Track` moving an angle to an earlier position when written, if a track item before it has no angle: it now gets an empty `gx:angles` element.
- Leave out `TrackItem`s without a time, with their array values, instead of writing a `gx:Track` which cannot be read back.
  Such items appended to `track_items` later are not written and are left out of `Track.whens`, `Track.coords`, `Track.angles` and `Track.geometry`.
- `Track` raises a `ValueError` if the numbers of `whens`, `coords` and given `angles` differ, including by a spare `None` or when only `whens` or `coords` is given, instead of returning an empty track.
  It also raises one if `angles` are given with `track_items`.
- Compare `altitude_mode` when a `LineString`, `LinearRing` or `Polygon` is tested for equality, as `Point` already does (#629).
  The `repr` of `Point`, `LineString` and `Polygon` names the module of an `AltitudeMode`, such as `fastkml.enums.AltitudeMode.absolute`, so that it can be evaluated.
- When `Point`, `LineString`, `LinearRing` and `Polygon` objects are tested for equality, an unset `extrude`, `tessellate` or `altitude_mode` equals its KML default, such as `False` or `AltitudeMode.clamp_to_ground`.
  Their extra keyword attributes are now compared on both sides, so comparing a geometry which has one with a geometry without it returns `False` instead of raising `AttributeError`.
- `Track` and `MultiTrack` likewise compare an unset `altitude_mode` as `AltitudeMode.clamp_to_ground`; they do not default `extrude` or `tessellate`, and `Polygon` equality still ignores the options of its boundary rings.

## 1.5.1 (2026/12/27)

- Fix `GroundOverlay`, `PhotoOverlay` and `ScreenOverlay` raising `TypeError` for additional keyword arguments, such as custom elements added through the registry.
- Test against surviving mutants with `mutmut`.
- Convert the README to Markdown, so that PyPI renders the project description again.

## 1.5.0 (2026/12/26)

- Drop support for Python 3.9 and 3.10.
- Add support for Python 3.15.
- Add `pyuppsala` as an alternative `lxml`-compatible XML backend, installable with `fastkml[pyuppsala]`.
- Add `fastkml.CDATA`, a `str` subclass for text that should be written as a CDATA section, such as HTML in a `description` (requires `lxml`).
- Add `Update`, `Create`, `Change`, and `Delete` element support to `NetworkLinkControl`.
- Constructor keyword arguments beyond `ns`/`name_spaces` (e.g. `id`, `target_id`) are now keyword-only across the base and mixin classes; update any `super().__init__()` calls that passed them positionally.
- Fix `from_string` crashing on XML strings with an encoding declaration.
- Fix `Document` writing its `Schema` elements after its features.
- Fix a crash parsing `gx:Track` timestamps when a `<when>` element is empty.
- Fix `KML` serializing a parsed `NetworkLinkControl` after the document's root feature instead of before it, which produced XML that failed its own bundled schema.
- Fix `StyleMap`/`Pair` silently discarding a nested `StyleMap` value instead of parsing it.
- Fix `SimpleField`/`SchemaData` type values rejecting a namespace-prefixed XSD type (e.g. `xsd:string`); the prefix is now stripped before matching.
- Replace mypy with `ty` and `pyrefly` for type checking, with expanded type-hint coverage across the codebase.
- Consolidate the architecture and usage guides into the Sphinx user documentation.

## 1.4.0 (2025/11/04)

- Optimize xml_subelement to avoid lxml O(n^2) slowdown by using SubElement [hirohira9119]

## 1.3.0 (2025/10/16)

- Improve README [Harshdev625]
- Fix base class of some classes from \_XMLObject to \_BaseObject [hirohira9119]
- Add custom_kwargs_getter support for multi-namespace handling [hirohira9119]
- Add support for GraalPy

## 1.2.0 (2025/10/01)

- Add extended data support for gx:Track.
- Drop support for Python 3.8.
- Add support for Python 3.14.
- Add support for PyPy 3.11.
- Add ruff for linting and code formatting.
- Add complexipy for complexity analysis.
- Add SimpleArrayData and SimpleArrayField [hirohira9119]

## 1.1.0 (2024/12/02)

- Add support for ScreenOverlay and Model.
- allow parsing kml files without namespace declarations.
- Add support for NetworkLinkControl. [Apurva Banka]

## 1.0 (2024/11/19)

- Drop Python 2 support
- Use pygeoif >=1.0
- Drop shapely native support
- Add type annotations
- refactor
- Use arrow instead of dateutil
- Add an informative `__repr__`
- Change the `from_string` method to a class method which returns a new instance.

## 0.12 (2020/09/23)

- add track and multi track [dericke]
- remove travis, add github actions
- raise error and debug log for no geometries found case [hyperknot]
- protect AttributeError from data element without value [fpassaniti]
- examples and fixes [heltonbiker]
- improve documentation [whatnick]

## 0.11.1 (2015/07/13)

- add travis deploy to travis.yml

## 0.11 (2015/07/10)

- handle coordinates tuples which contain spaces

## 0.10 (2015/06/09)

- Fix bug when the fill or outline attributes of a PolyStyle are float strings

## 0.9 (2014/10/17)

- Add tox.ini for running tests using tox [Ian Lee]
- Add documentation, hosted at <https://fastkml.readthedocs.org> [Ian Lee]

## 0.8 (2014/09/18)

- Add support for address and phoneNumber [Ian Lee]
- Add support for Ground Overlay kml [Ian Lee]

## 0.7 (2014/08/01)

- Handle case where Document booleans (visibility,isopen) are 'true' or 'false' [jwhelland]
- test case additions and lxml warning [Ian Lee]
- pep8-ify source code (except test_main.py) [Ian Lee]
- pyflakes-ify source code (except \_\_init\_\_.py) [Ian Lee]

## 0.6 (2014/05/29)

- add Schema
- add SchemaData
- make use of lxmls default namespace

## 0.5 (2013/10/23)

- handle big files with huge_tree for lxml [Egil Moeller]
- bugfixes

## 0.4 (2013/09/05)

- adds the ability to add untyped extended data / named value pairs [Denis Krienbuehl]

## 0.3 (2012/11/15)

- specify minor python versions tested with Travis CI
- add support for tessellation, altitudeMode and extrude to Geometries
- move implementation of geometry from kml.Placemark to geometry.Geometry
- add support for heterogenous GeometryCollection
- python 3 compatible
- fix test for python 3
- change license to LGPL
- register namespaces for a more pleasant, human readable xml output

## 0.2 (2012/07/27)

- remove dependency on shapely
- add more functionality

## 0.1.1 (2012/06/29)

- add MANIFEST.in

## 0.1 (2012/06/27)

- initial release
