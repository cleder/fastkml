# Copyright (C) 2012 - 2023 Christian Ledermann
#
# This library is free software; you can redistribute it and/or modify it under
# the terms of the GNU Lesser General Public License as published by the Free
# Software Foundation; either version 2.1 of the License, or (at your option)
# any later version.
#
# This library is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
# FOR A PARTICULAR PURPOSE.  See the GNU Lesser General Public License for more
# details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this library; if not, write to the Free Software Foundation, Inc.,
# 51 Franklin Street, Fifth Floor, Boston, MA  02110-1301 USA

"""
The positions of a gx:Track.

A position is one point in time on a track, made of a when, an optional
gx:coord, an optional gx:angles and the matching values of the extended data
arrays. An empty gx:coord or gx:angles means that there is no data for the
position. This module keeps those parallel elements aligned.
"""

from collections.abc import Callable
from collections.abc import Collection
from collections.abc import Iterable
from collections.abc import Sequence
from copy import copy
from dataclasses import dataclass
from dataclasses import replace
from enum import Enum
from math import isnan
from typing import TYPE_CHECKING
from typing import Any
from typing import cast

import pygeoif.geometry as geo
from pygeoif.types import PointType

from fastkml import config
from fastkml.enums import Verbosity
from fastkml.helpers import datetime_subelement_list
from fastkml.helpers import handle_error
from fastkml.helpers import xml_subelement
from fastkml.times import KmlDateTime
from fastkml.types import Element

if TYPE_CHECKING:
    from fastkml.base import _XMLObject
    from fastkml.data import ExtendedData
    from fastkml.data import SchemaData
    from fastkml.gx.track import Track

# which positions are kept, and the array lengths which have one value for each
ArrayFilter = tuple[list[bool], set[int]]


@dataclass(frozen=True)
class Angle:
    """
    The gx:angles element specifies the heading, tilt, and roll.

    The angles are specified in degrees, and the
    default values are 0 (heading and tilt) and 0 (roll). The angles
    are specified in the following order: heading, tilt, roll.
    """

    heading: float = 0.0
    tilt: float = 0.0
    roll: float = 0.0

    @property
    def coords(self) -> PointType:
        """
        Get the coordinates of the angle.

        Returns
        -------
        PointType
            The coordinates of the angle.

        """
        return (self.heading, self.tilt, self.roll)


@dataclass(frozen=True)
class TrackItem:
    """
    A track item describes an objects position and heading at a specific time.

    A coord or angle of None means that there is no data for that time.
    """

    when: KmlDateTime
    coord: geo.Point | None
    angle: Angle | None = None


def _normalise(item: TrackItem) -> TrackItem:
    """Give a coordinate or angle which holds no data, such as NaN, None."""
    if item.coord is not None and item.coord.is_empty:
        item = replace(item, coord=None)
    if item.angle is not None and _none_if_missing(item.angle.coords) is None:
        item = replace(item, angle=None)
    return item


def is_position(item: TrackItem) -> bool:
    """Tell whether a track item has the time a position needs."""
    return item.when is not None


class _Unusable(Enum):
    """
    Mark an invalid element, which unlike an empty one holds a position.

    The readers return it, and _align replaces it with None.
    """

    INVALID = "invalid"


def _check_values(values: tuple[float, ...], sizes: tuple[int, ...]) -> None:
    """Raise a ValueError for a wrong number of values or NaN."""
    if values and len(values) not in sizes:
        msg = f"Wrong number of values: {len(values)}"
        raise ValueError(msg)
    if any(isnan(value) for value in values):
        msg = "Not a number"
        raise ValueError(msg)


def _parse_values(
    *,
    element: Element,
    subelement: Element,
    sizes: tuple[int, ...],
    expected: str,
    strict: bool,
) -> PointType | None:
    """
    Parse the numbers of a gx:coord or gx:angles element.

    Parameters
    ----------
    element : Element
        The gx:Track element, used in the error message.
    subelement : Element
        The gx:coord or gx:angles element to parse.
    sizes : tuple[int, ...]
        The allowed numbers of values.
    expected : str
        The name of the expected content, used in the error message.
    strict : bool
        Raise on an error instead of logging it.

    Returns
    -------
    PointType or None
        The values, or None for an empty element and, when not strict, for a
        non-numeric value, NaN or a number of values not in `sizes`.

    """
    try:
        values = tuple(float(value) for value in (subelement.text or "").split())
        _check_values(values, sizes)
    except ValueError as exc:
        handle_error(
            error=exc,
            strict=strict,
            element=element,
            node=subelement,
            expected=expected,
        )
        return None
    return cast("PointType", values) if values else None


def _read_whens(
    element: Element,
    ns: str,
    *,
    strict: bool,
) -> list[KmlDateTime | _Unusable | None]:
    """Read the when elements, None if empty, INVALID if not usable."""
    args_list: list[KmlDateTime | _Unusable | None] = []
    for subelement in element.findall(f"{ns}when"):
        when: KmlDateTime | _Unusable | None = None
        try:
            if text := (subelement.text or "").strip():
                when = KmlDateTime.parse(text)
        except ValueError as exc:
            handle_error(
                error=exc,
                strict=strict,
                element=element,
                node=subelement,
                expected="DateTime",
            )
            when = _Unusable.INVALID
        args_list.append(when)
    return args_list


def _read_coords(
    element: Element,
    ns: str,
    *,
    strict: bool,
) -> list[PointType | _Unusable | None]:
    """Read the gx:coord elements, None if empty, INVALID if not usable."""
    args_list: list[PointType | _Unusable | None] = []
    for subelement in element.findall(f"{ns}coord"):
        coord = _parse_values(
            element=element,
            subelement=subelement,
            sizes=(2, 3),
            expected="Coordinates",
            strict=strict,
        )
        invalid = coord is None and (subelement.text or "").strip()
        args_list.append(_Unusable.INVALID if invalid else coord)
    return args_list


def _read_angles(
    element: Element,
    ns: str,
    *,
    strict: bool,
) -> list[PointType | None]:
    """Read the gx:angles elements, None if empty or not usable."""
    return [
        _parse_values(
            element=element,
            subelement=subelement,
            sizes=(1, 2, 3),
            expected="Angles",
            strict=strict,
        )
        for subelement in element.findall(f"{ns}angles")
    ]


def _select_schema_values(
    element: Any,
    kept: Sequence[bool],
    sizes: Collection[int],
) -> Any:
    """Copy a SchemaData with its arrays filtered, Data has no arrays."""
    if not hasattr(element, "array_data"):
        return element
    schema_data = cast("SchemaData", copy(element))
    schema_data.array_data = [copy(array) for array in schema_data.array_data]
    for array in schema_data.array_data:
        if len(array.data) in sizes:
            # an array may be shorter than the positions, never longer
            array.data = [
                value for value, keep in zip(array.data, kept, strict=False) if keep
            ]
    return schema_data


def _select_array_values(
    extended_data: "ExtendedData",
    kept: Sequence[bool],
    sizes: Collection[int],
) -> "ExtendedData":
    """
    Remove the array values of the track positions which are left out.

    Parameters
    ----------
    extended_data : ExtendedData
        The extended data of the track, which is not modified.
    kept : Sequence[bool]
        For each position whether it is kept.
    sizes : Collection[int]
        The lengths of the arrays which hold one value per position.

    Returns
    -------
    ExtendedData
        A copy in which the arrays with one value per position are filtered.

    """
    result = copy(extended_data)
    result.elements = [
        _select_schema_values(element, kept, sizes)
        for element in extended_data.elements
    ]
    return result


def select_array_values(
    extended_data: "ExtendedData | None",
    filters: Sequence[ArrayFilter],
) -> "ExtendedData | None":
    """
    Remove the array values of the positions which are left out.

    Parameters
    ----------
    extended_data : ExtendedData, optional
        The extended data of the track, which is not modified.
    filters : Sequence[ArrayFilter]
        The records of the kept positions, applied in order.

    Returns
    -------
    ExtendedData or None
        The extended data, a copy if anything is filtered.

    """
    for kept, sizes in filters:
        if extended_data:
            extended_data = _select_array_values(extended_data, kept, sizes)
    return extended_data


def _keep(values: list[Any], kept: Sequence[bool]) -> list[Any]:
    """Filter values which have one entry per position, leave others alone."""
    if len(values) != len(kept):
        return values
    return [value for value, keep in zip(values, kept, strict=True) if keep]


def _skip_surplus_empty(
    whens: list[Any],
    coords: list[Any],
    angles: list[PointType | None],
) -> tuple[list[Any], list[Any], list[PointType | None], list[ArrayFilter]]:
    """
    Skip the empty elements which make the difference in the numbers.

    The empty timestamps are skipped, and the empty coordinates too if the rest
    match. The angles and array values of a skipped element are removed.
    """
    found = [when for when in whens if when is not None]
    positions = [coord for coord in coords if coord is not None]
    skip_coords = len(found) == len(positions)
    empty = [whens] if found else []
    if found and skip_coords:
        empty.append(coords)
    filters: list[ArrayFilter] = []
    for elements in empty:
        if None in elements:
            kept = [element is not None for element in elements]
            angles = _keep(angles, kept)
            filters.append((kept, {len(kept)}))
    return found, positions if skip_coords else coords, angles, filters


def _pad_positions(
    whens: list[Any],
    coords: list[Any],
) -> tuple[list[Any], list[Any], ArrayFilter]:
    """
    Pad the shorter of timestamps and coordinates, marking the padding unusable.

    The array values of the positions without a time, without a partner or with
    an invalid coordinate are removed, also from arrays with one value per
    element of the shorter list.
    """
    sizes = {len(whens), len(coords)}
    length = max(sizes)
    whens = whens + [None] * (length - len(whens))
    coords = coords + [_Unusable.INVALID] * (length - len(coords))
    unusable = (None, _Unusable.INVALID)
    kept = [
        when not in unusable and coord is not _Unusable.INVALID
        for when, coord in zip(whens, coords, strict=True)
    ]
    return whens, coords, (kept, sizes)


def _none_if_missing(values: PointType | None) -> PointType | None:
    """Treat an empty coordinate or angle, or one with NaN, as None."""
    if values is None or not len(values) or any(isnan(value) for value in values):
        return None
    return values


def _align(
    whens: list[Any],
    coords: list[Any],
    angles: list[PointType | None],
    report: Callable[[int, int], None],
) -> tuple[list[Any], list[Any], list[PointType | None], list[ArrayFilter]]:
    """
    Give timestamps, coordinates and angles one entry per position.

    None marks an empty element and _Unusable.INVALID an invalid one. A position
    needs a time and is left out if its coordinate is invalid. With equal
    numbers of timestamps and coordinates they are matched by position. With
    different numbers the empty elements are surplus, if the others match.
    Otherwise `report` is called, and unless it raises, they are matched by
    position, leaving out those without a partner.

    Parameters
    ----------
    whens : list[Any]
        The timestamps.
    coords : list[Any]
        The coordinates.
    angles : list[PointType or None]
        The angles, which may be fewer than the positions.
    report : Callable[[int, int], None]
        Called with the numbers of non-empty timestamps and coordinates, if they
        cannot be matched.

    Returns
    -------
    tuple[list, list, list, list[ArrayFilter]]
        The timestamps, None for a position to leave out, the coordinates, the
        angles and the records for filtering the extended data.

    """
    filters: list[ArrayFilter] = []
    if len(whens) != len(coords):
        when_count = sum(when is not None for when in whens)
        coord_count = sum(coord is not None for coord in coords)
        if when_count in (coord_count, len(coords)):
            whens, coords, angles, filters = _skip_surplus_empty(whens, coords, angles)
        else:
            report(when_count, coord_count)
            whens, coords, array_filter = _pad_positions(whens, coords)
            filters.append(array_filter)
    whens = [
        None if _Unusable.INVALID in (when, coord) else when
        for when, coord in zip(whens, coords, strict=True)
    ]
    coords = [None if coord is _Unusable.INVALID else coord for coord in coords]
    if None in whens:
        kept = [when is not None for when in whens]
        filters.append((kept, {len(kept)}))
    return whens, coords, angles, filters


def _track_items(
    whens: list[KmlDateTime | None],
    coords: list[PointType | None],
    angles: list[PointType | None],
) -> list[TrackItem]:
    """Create the track items of aligned values, leaving out those without a time."""
    padded = [*angles, *[None] * (len(whens) - len(angles))]
    return [
        TrackItem(
            when=when,
            coord=None if coord is None else geo.Point(*coord),
            angle=None if angle is None else Angle(*angle),
        )
        for when, coord, angle in zip(whens, coords, padded, strict=False)
        if when is not None
    ]


def _reject(when_count: int, coord_count: int) -> None:
    """Raise for timestamps and coordinates which cannot be matched."""
    msg = f"Cannot match {when_count} non-empty whens to {coord_count} non-empty coords"
    raise ValueError(msg)


def build_positions(
    *,
    track_items: Iterable[TrackItem] | None,
    whens: Iterable[KmlDateTime | None] | None,
    coords: Iterable[PointType | None] | None,
    angles: Iterable[PointType | None] | None,
) -> tuple[list[TrackItem], list[ArrayFilter]]:
    """
    Build the positions of a track from the arguments of its constructor.

    Parameters
    ----------
    track_items : Iterable[TrackItem], optional
        Ready made positions, those without a time are left out. If given, the other
        arguments are not used.
    whens : Iterable[KmlDateTime or None], optional
        The timestamps.
    coords : Iterable[PointType or None], optional
        The coordinates.
    angles : Iterable[PointType or None], optional
        The angles.

    Returns
    -------
    tuple[list[TrackItem], list[ArrayFilter]]
        The positions and the records for `select_array_values`.

    Raises
    ------
    ValueError
        If the numbers of `whens` and `coords` cannot be matched.

    """
    if track_items and (items := list(track_items)):
        kept = [is_position(item) for item in items]
        filters = [] if all(kept) else [(kept, {len(kept)})]
        return [_normalise(item) for item in items if is_position(item)], filters
    whens = list(whens or ())
    coords = [_none_if_missing(coord) for coord in coords or ()]
    aligned_whens, aligned_coords, aligned_angles, filters = _align(
        whens,
        coords,
        [_none_if_missing(angle) for angle in angles or ()],
        _reject,
    )
    if all(when is None for when in whens):
        # no position is left, so neither is any of its array values
        sizes = {len(whens), len(coords)} - {0}
        filters = [([False] * max(sizes), sizes)] if sizes else []
    return _track_items(aligned_whens, aligned_coords, aligned_angles), filters


def read_positions(
    *,
    element: Element,
    ns: str,  # noqa: ARG001
    name_spaces: dict[str, str],
    node_name: str,  # noqa: ARG001
    kwarg: str,
    classes: tuple[type[object], ...],  # noqa: ARG001
    strict: bool,
) -> dict[str, Any]:
    """
    Read the positions of a gx:Track element.

    Parameters
    ----------
    element : Element
        The gx:Track element.
    ns : str
        Unused, the elements of a position are in different namespaces.
    name_spaces : dict[str, str]
        The dictionary of namespace prefixes and URIs.
    node_name : str
        Unused, part of the registry interface.
    kwarg : str
        The name of the keyword argument for the positions.
    classes : tuple[type[object], ...]
        Unused, part of the registry interface.
    strict : bool
        Raise on an invalid track instead of logging it.

    Returns
    -------
    dict[str, Any]
        The positions under `kwarg` and, under "array_filters", the records for
        `select_array_values`. Empty without any position elements.

    """

    def first(
        read: Callable[..., list[Any]],
        ns_ids: tuple[str, ...],
    ) -> list[Any]:
        for ns_id in ns_ids:
            if values := read(element, name_spaces.get(ns_id, ""), strict=strict):
                return values
        return []

    whens = first(_read_whens, ("kml", "gx", ""))
    coords = first(_read_coords, ("gx", ""))
    angles = first(_read_angles, ("gx", ""))
    if not (whens or coords):
        return {}

    def report(when_count: int, coord_count: int) -> None:
        handle_error(
            error=ValueError(
                f"{when_count} non-empty when, {coord_count} non-empty coord",
            ),
            strict=strict,
            element=element,
            node=element,
            expected="equal numbers of when and coord",
        )

    whens, coords, angles, filters = _align(whens, coords, angles, report)
    return {kwarg: _track_items(whens, coords, angles), "array_filters": filters}


def _write_values(
    element: Element,
    tag: str,
    values: PointType | None,
    precision: int | None,
) -> None:
    """Add a gx:coord or gx:angles element, empty if there are no values."""
    subelement = config.etree.SubElement(element, tag)
    if values is None:
        return
    if precision is None:
        subelement.text = " ".join(str(value) for value in values)
    else:
        subelement.text = " ".join(f"{value:.{precision}f}" for value in values)


def write_positions(
    obj: "_XMLObject",
    *,
    element: Element,
    attr_name: str,  # noqa: ARG001
    node_name: str,  # noqa: ARG001
    precision: int | None,
    verbosity: Verbosity,
    default: str | None,  # noqa: ARG001
) -> None:
    """
    Write the positions of a track: all when, all gx:coord, then all gx:angles.

    Track items without a time are not written. Every item gets a gx:coord element,
    empty if it has no coordinate. If any item has an angle, every item gets a
    gx:angles element, empty if it has none.

    Parameters
    ----------
    obj : _XMLObject
        The track.
    element : Element
        The gx:Track element to add the subelements to.
    attr_name : str
        Unused, part of the registry interface.
    node_name : str
        Unused, part of the registry interface.
    precision : int, optional
        The number of decimals of the coordinates and angles.
    verbosity : Verbosity
        The verbosity level.
    default : str, optional
        Unused, part of the registry interface.

    """
    datetime_subelement_list(
        obj,
        element=element,
        attr_name="whens",
        node_name="when",
        precision=precision,
        verbosity=verbosity,
        default=None,
    )
    track_items = [item for item in cast("Track", obj).track_items if is_position(item)]
    for item in track_items:
        _write_values(
            element,
            f"{obj.ns}coord",
            next(iter(item.coord.coords), None) if item.coord else None,
            precision,
        )
    if all(item.angle is None for item in track_items):
        return
    for item in track_items:
        _write_values(
            element,
            f"{obj.ns}angles",
            None if item.angle is None else item.angle.coords,
            precision,
        )


def write_position_extended_data(
    obj: "_XMLObject",
    *,
    element: Element,
    attr_name: str,
    node_name: str,
    precision: int | None,
    verbosity: Verbosity,
    default: "_XMLObject | None",
) -> None:
    """
    Write the extended data of a track, without values of unwritten positions.

    Parameters
    ----------
    obj : _XMLObject
        The track, which is not modified.
    element : Element
        The gx:Track element to add the subelement to.
    attr_name : str
        The name of the extended data attribute.
    node_name : str
        The name of the subelement.
    precision : int, optional
        The number of decimals of numerical values.
    verbosity : Verbosity
        The verbosity level.
    default : _XMLObject, optional
        The default value of the attribute.

    """
    track = cast("Track", obj)
    kept = [is_position(item) for item in track.track_items]
    if not all(kept):
        track = copy(track)
        track.extended_data = select_array_values(
            track.extended_data,
            [(kept, {len(kept)})],
        )
    xml_subelement(
        track,
        element=element,
        attr_name=attr_name,
        node_name=node_name,
        precision=precision,
        verbosity=verbosity,
        default=default,
    )
