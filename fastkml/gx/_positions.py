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
from dataclasses import fields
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
# called with the name and number of elements which do not match the timestamps
Report = Callable[[str, int, int], None]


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

    def __repr__(self) -> str:
        """Reconstruct the angle using its public name."""
        return _position_repr(self)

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

    def __repr__(self) -> str:
        """Reconstruct the track item using its public name."""
        return _position_repr(self)

    @property
    def coord_values(self) -> PointType | None:
        """
        Get the numbers of the coordinate.

        Returns
        -------
        PointType or None
            The longitude, latitude and any altitude, or None without a point.

        """
        return next(iter(self.coord.coords), None) if self.coord else None

    @property
    def angle_values(self) -> PointType | None:
        """
        Get the numbers of the angle.

        Returns
        -------
        PointType or None
            The heading, tilt and roll, or None without an angle.

        """
        return None if self.angle is None else self.angle.coords


def _position_repr(position: Angle | TrackItem) -> str:
    """Qualify the public gx classes and keep inherited dataclass fields."""
    cls = type(position)
    prefix = "fastkml.gx." if cls in (Angle, TrackItem) else ""
    args = ", ".join(
        f"{field.name}={getattr(position, field.name)!r}"
        for field in fields(position)
        if field.init and field.repr
    )
    return f"{prefix}{cls.__qualname__}({args})"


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


class _Marker(Enum):
    """
    Mark an element without a usable value, as _Marker.UNUSABLE.

    That is an invalid gx:coord, or an empty or invalid when. For padding it also
    stands for a missing gx:coord. None, in contrast, is an empty gx:coord, which
    means that there is no data for the position.
    """

    UNUSABLE = "unusable"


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
) -> list[KmlDateTime | _Marker]:
    """Read the when elements, marked if empty or not usable."""
    args_list: list[KmlDateTime | _Marker] = []
    empty: list[Element] = []
    for subelement in element.findall(f"{ns}when"):
        if not (text := (subelement.text or "").strip()):
            empty.append(subelement)
            args_list.append(_Marker.UNUSABLE)
            continue
        try:
            args_list.append(KmlDateTime.parse(text))
        except ValueError as exc:
            handle_error(
                error=exc,
                strict=strict,
                element=element,
                node=subelement,
                expected="DateTime",
            )
            args_list.append(_Marker.UNUSABLE)
    if empty:
        # each report holds the whole track, so there is only one for all of them
        handle_error(
            error=ValueError("Empty when"),
            strict=strict,
            element=element,
            node=empty[0],
            expected="DateTime",
        )
    return args_list


def _read_coords(
    element: Element,
    ns: str,
    *,
    strict: bool,
) -> list[PointType | _Marker | None]:
    """Read the gx:coord elements, None if empty, unusable ones marked."""
    args_list: list[PointType | _Marker | None] = []
    for subelement in element.findall(f"{ns}coord"):
        coord = _parse_values(
            element=element,
            subelement=subelement,
            sizes=(2, 3),
            expected="Coordinates",
            strict=strict,
        )
        invalid = coord is None and (subelement.text or "").strip()
        args_list.append(_Marker.UNUSABLE if invalid else coord)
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
    coords = coords + [_Marker.UNUSABLE] * (length - len(coords))
    unusable = (None, _Marker.UNUSABLE)
    kept = [
        when not in unusable and coord is not _Marker.UNUSABLE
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
    angle_count: int,
    report: Report,
) -> tuple[list[Any], list[Any], list[ArrayFilter]]:
    """
    Give timestamps and coordinates one entry per position.

    None marks an empty gx:coord and _Marker.UNUSABLE an unusable element. A
    position needs a time and is left out if either is unusable. With equal
    numbers of timestamps and coordinates they are matched by position. With
    different numbers `report` is called, and unless it raises, they are matched
    by position, leaving out those without a partner. `report` is also called for
    angles of which there are some, but not one for every timestamp.

    Parameters
    ----------
    whens : list[Any]
        The timestamps.
    coords : list[Any]
        The coordinates.
    angle_count : int
        The number of angles.
    report : Report
        Called if the numbers differ, see `_reject_counts`.

    Returns
    -------
    tuple[list, list, list[ArrayFilter]]
        The timestamps, None for a position to leave out, the coordinates and
        the records for filtering the extended data.

    """
    filters: list[ArrayFilter] = []
    when_count = len(whens)
    if when_count != len(coords):
        report("coords", when_count, len(coords))
        whens, coords, array_filter = _pad_positions(whens, coords)
        filters.append(array_filter)
    if angle_count and angle_count != when_count:
        report("angles", when_count, angle_count)
    whens = [
        None if _Marker.UNUSABLE in (when, coord) else when
        for when, coord in zip(whens, coords, strict=True)
    ]
    coords = [None if coord is _Marker.UNUSABLE else coord for coord in coords]
    if None in whens:
        kept = [when is not None for when in whens]
        filters.append((kept, {len(kept)}))
    return whens, coords, filters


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


def _reject_counts(name: str, when_count: int, count: int) -> None:
    """Raise for a number of `name` which differs from that of the timestamps."""
    msg = f"Cannot match {when_count} whens to {count} {name}"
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
        If the numbers of `whens` and `coords` differ, or if there are `angles`
        and their number differs too.

    """
    if track_items and (items := list(track_items)):
        kept = [is_position(item) for item in items]
        filters = [] if all(kept) else [(kept, {len(kept)})]
        return [_normalise(item) for item in items if is_position(item)], filters
    whens = list(whens or ())
    coords = [_none_if_missing(coord) for coord in coords or ()]
    angles = [_none_if_missing(angle) for angle in angles or ()]
    aligned_whens, aligned_coords, filters = _align(
        whens,
        coords,
        len(angles),
        _reject_counts,
    )
    return _track_items(aligned_whens, aligned_coords, angles), filters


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
    if not any((whens, coords, angles)):
        return {}

    def report(name: str, when_count: int, count: int) -> None:
        handle_error(
            error=ValueError(f"{when_count} when, {count} {name}"),
            strict=strict,
            element=element,
            node=element,
            expected=f"equal numbers of when and {name}",
        )

    whens, coords, filters = _align(whens, coords, len(angles), report)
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
            item.coord_values,
            precision,
        )
    if all(item.angle is None for item in track_items):
        return
    for item in track_items:
        _write_values(
            element,
            f"{obj.ns}angles",
            item.angle_values,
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
