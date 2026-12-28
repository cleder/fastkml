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

"""GX Track Extension."""

import logging
from collections.abc import Collection
from collections.abc import Iterable
from collections.abc import Sequence
from copy import copy
from dataclasses import dataclass
from enum import Enum
from math import isnan
from typing import TYPE_CHECKING
from typing import Any
from typing import cast

import pygeoif.geometry as geo
from pygeoif.types import PointType

from fastkml import config
from fastkml.abstract_geometry import _Geometry
from fastkml.enums import AltitudeMode
from fastkml.enums import Verbosity
from fastkml.helpers import bool_subelement
from fastkml.helpers import coords_subelement_list
from fastkml.helpers import datetime_subelement_list
from fastkml.helpers import enum_subelement
from fastkml.helpers import handle_error
from fastkml.helpers import subelement_bool_kwarg
from fastkml.helpers import subelement_enum_kwarg
from fastkml.helpers import xml_subelement_list
from fastkml.helpers import xml_subelement_list_kwarg
from fastkml.registry import RegistryItem
from fastkml.registry import registry
from fastkml.times import KmlDateTime
from fastkml.types import Element

if TYPE_CHECKING:
    from fastkml.base import _XMLObject
    from fastkml.data import ExtendedData
    from fastkml.data import SchemaData


__all__ = [
    "Angle",
    "MultiTrack",
    "Track",
    "TrackItem",
    "track_items_to_geometry",
    "tracks_to_geometry",
]

logger = logging.getLogger(__name__)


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
    """A track item describes an objects position and heading at a specific time."""

    when: KmlDateTime
    coord: geo.Point
    angle: Angle | None = None


def _has_coord(item: TrackItem) -> bool:
    """Tell whether a track item has a coordinate, which a position needs."""
    return item.coord is not None and not item.coord.is_empty


def track_items_to_geometry(track_items: Iterable[TrackItem]) -> geo.LineString:
    """
    Convert a sequence of TrackItems to a LineString geometry.

    Args:
    ----
        track_items : Iterable[TrackItem]
            A sequence of TrackItems.

    Returns:
    -------
        geo.LineString
            A LineString geometry representing the track.

    """
    return geo.LineString.from_points(
        *[item.coord for item in track_items if item.coord is not None],
    )


class _Unusable(Enum):
    """
    Mark an invalid element, which unlike an empty one holds a position.

    The readers return it, and Track._get_kwargs replaces it with None.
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


def track_whens_subelement_list_kwarg(
    *,
    element: Element,
    ns: str,
    name_spaces: dict[str, str],  # noqa: ARG001
    node_name: str,
    kwarg: str,
    classes: tuple[type[object], ...],
    strict: bool,
) -> dict[str, list[KmlDateTime | _Unusable | None]]:
    """
    Extract the timestamps of the when subelements.

    Parameters
    ----------
    element : Element
        The gx:Track element.
    ns : str
        The namespace of the subelements.
    name_spaces : dict[str, str]
        Unused, part of the registry interface.
    node_name : str
        The name of the subelements.
    kwarg : str
        The name of the keyword argument.
    classes : tuple[type[object], ...]
        The class which parses the timestamps.
    strict : bool
        Raise on an invalid value instead of logging it.

    Returns
    -------
    dict[str, list[KmlDateTime or _Unusable or None]]
        The entries under `kwarg`, None for an empty element and, when not
        strict, _Unusable.INVALID for an invalid one.

    """
    cls = cast("type[KmlDateTime]", classes[0])
    args_list: list[KmlDateTime | _Unusable | None] = []
    for subelement in element.findall(f"{ns}{node_name}"):
        when: KmlDateTime | _Unusable | None = None
        try:
            text = subelement.text or ""
            if text.strip():
                when = cls.parse(text)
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
    return {kwarg: args_list} if args_list else {}


def track_coords_subelement_list_kwarg(
    *,
    element: Element,
    ns: str,
    name_spaces: dict[str, str],  # noqa: ARG001
    node_name: str,
    kwarg: str,
    classes: tuple[type[object], ...],  # noqa: ARG001
    strict: bool,
) -> dict[str, list[PointType | _Unusable | None]]:
    """
    Extract the positions of the gx:coord subelements.

    Every subelement yields one entry, so the coordinates stay paired with
    their timestamps.

    Parameters
    ----------
    element : Element
        The gx:Track element.
    ns : str
        The namespace of the subelements.
    name_spaces : dict[str, str]
        Unused, part of the registry interface.
    node_name : str
        The name of the subelements.
    kwarg : str
        The name of the keyword argument.
    classes : tuple[type[object], ...]
        Unused, part of the registry interface.
    strict : bool
        Raise on an invalid value instead of logging it.

    Returns
    -------
    dict[str, list[PointType or _Unusable or None]]
        The entries under `kwarg`, None for an empty element and, when not
        strict, _Unusable.INVALID for an invalid one.

    """
    args_list: list[PointType | _Unusable | None] = []
    for subelement in element.findall(f"{ns}{node_name}"):
        coord = _parse_values(
            element=element,
            subelement=subelement,
            sizes=(2, 3),
            expected="Coordinates",
            strict=strict,
        )
        invalid = coord is None and (subelement.text or "").strip()
        args_list.append(_Unusable.INVALID if invalid else coord)
    return {kwarg: args_list} if args_list else {}


def angles_subelement_list_kwarg(
    *,
    element: Element,
    ns: str,
    name_spaces: dict[str, str],  # noqa: ARG001
    node_name: str,
    kwarg: str,
    classes: tuple[type[object], ...],  # noqa: ARG001
    strict: bool,
) -> dict[str, list[PointType]]:
    """
    Extract the heading, tilt and roll values of the gx:angles subelements.

    Every subelement yields one entry, so the angles keep their position.

    Parameters
    ----------
    element : Element
        The gx:Track element.
    ns : str
        The namespace of the subelements.
    name_spaces : dict[str, str]
        Unused, part of the registry interface.
    node_name : str
        The name of the subelements.
    kwarg : str
        The name of the keyword argument.
    classes : tuple[type[object], ...]
        Unused, part of the registry interface.
    strict : bool
        Raise on an invalid value instead of logging it.

    Returns
    -------
    dict[str, list[PointType]]
        The entries under `kwarg`, zero angles for an empty element and, when
        not strict, for an invalid one.

    """
    args_list = [
        _parse_values(
            element=element,
            subelement=subelement,
            sizes=(1, 2, 3),
            expected="Angles",
            strict=strict,
        )
        or (0.0, 0.0, 0.0)
        for subelement in element.findall(f"{ns}{node_name}")
    ]
    return {kwarg: args_list} if args_list else {}


def track_angles_subelement_list(
    obj: "_XMLObject",
    *,
    element: Element,
    attr_name: str,  # noqa: ARG001
    node_name: str,
    precision: int | None,
    verbosity: Verbosity,  # noqa: ARG001
    default: str | None,  # noqa: ARG001
) -> None:
    """
    Create one gx:angles element per track item, if any of them has an angle.

    A track item without an angle gets an empty element, so the following angles
    keep their position.
    """
    track_items = [item for item in cast("Track", obj).track_items if _has_coord(item)]
    if not any(item.angle for item in track_items):
        return
    for item in track_items:
        subelement = config.etree.SubElement(element, f"{obj.ns}{node_name}")
        if item.angle is None:
            continue
        values = item.angle.coords
        if precision is None:
            subelement.text = " ".join(str(value) for value in values)
        else:
            subelement.text = " ".join(f"{value:.{precision}f}" for value in values)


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


def _drop_untimed(
    whens: list[KmlDateTime | None],
    coords: list[PointType | None],
) -> list[PointType | None]:
    """Leave out the coordinates of the positions which have no timestamp."""
    return [
        None if when is None else coord
        for when, coord in zip(whens, coords, strict=True)
    ]


def _align_positions(
    whens: list[KmlDateTime | None],
    coords: list[PointType | None],
    extended_data: "ExtendedData | None",
) -> tuple[
    list[KmlDateTime | None],
    list[PointType | None],
    "ExtendedData | None",
]:
    """
    Match the timestamps to the coordinates, where None is an unusable element.

    With equal numbers of both they are matched by position, and a position
    lacking either is left out. With different numbers the unusable elements are
    surplus, if the others match.

    Parameters
    ----------
    whens : list[KmlDateTime or None]
        The timestamps of the track.
    coords : list[PointType or None]
        The coordinates of the track.
    extended_data : ExtendedData, optional
        The extended data of the track.

    Returns
    -------
    tuple[list, list, ExtendedData or None]
        The timestamps and coordinates to pair up, and the extended data without
        the array values of the positions which are left out.

    """
    found: list[KmlDateTime | None] = [when for when in whens if when is not None]
    positions: list[PointType | None] = [c for c in coords if c is not None]
    if not found and not positions:
        # without any timestamp or coordinate no position is left
        whens = [None] * len(coords)
    if len(whens) == len(coords):
        coords = _drop_untimed(whens, coords)
    elif len(found) == len(positions):
        # surplus empty elements do not stand for a position
        return found, positions, extended_data
    elif len(found) == len(coords):
        whens = found
    else:
        msg = f"Cannot match {len(found)} whens to {len(positions)} coords"
        raise ValueError(msg)
    if extended_data and None in coords:
        kept = [coord is not None for coord in coords]
        extended_data = _select_array_values(extended_data, kept, {len(kept)})
    return whens, coords, extended_data


def _drop_empty_values(kwargs: dict[str, Any], elements: list[Any]) -> None:
    """
    Remove the angles and array values of the empty elements which are skipped.

    Parameters
    ----------
    kwargs : dict[str, Any]
        The keyword arguments of the track, whose angles and extended data are
        replaced.
    elements : list[Any]
        The timestamps or coordinates, None where an element is empty.

    """
    if None not in elements:
        return
    kept = [element is not None for element in elements]
    angles = kwargs.get("angles", [])
    if len(angles) == len(kept):
        kwargs["angles"] = [
            angle for angle, keep in zip(angles, kept, strict=True) if keep
        ]
    if extended_data := kwargs.get("extended_data"):
        kwargs["extended_data"] = _select_array_values(
            extended_data,
            kept,
            {len(kept)},
        )


def _skip_spare_empty(
    kwargs: dict[str, Any],
    found: list[Any],
    positions: list[Any],
) -> None:
    """
    Skip the empty elements, which make the difference in the numbers.

    The empty timestamps are skipped, and the empty coordinates too if the rest
    match.

    Parameters
    ----------
    kwargs : dict[str, Any]
        The keyword arguments of the track, which are modified.
    found : list[Any]
        The timestamps without the empty elements.
    positions : list[Any]
        The coordinates without the empty elements.

    """
    whens, coords = kwargs.get("whens", []), kwargs.get("coords", [])
    skip_coords = len(found) == len(positions)
    if found:
        _drop_empty_values(kwargs, whens)
        if skip_coords:
            _drop_empty_values(kwargs, coords)
    kwargs["whens"] = found
    if skip_coords:
        kwargs["coords"] = positions


def _pad_positions(kwargs: dict[str, Any]) -> None:
    """
    Pad the shorter of timestamps and coordinates with None.

    The array values of the positions without a partner or with an unusable
    element are removed, also from arrays with one value per element of the
    shorter list.

    Parameters
    ----------
    kwargs : dict[str, Any]
        The keyword arguments of the track, which are modified.

    """
    whens, coords = kwargs.get("whens", []), kwargs.get("coords", [])
    length = max(len(whens), len(coords))
    sizes = {len(whens), len(coords)}
    whens = whens + [None] * (length - len(whens))
    coords = coords + [None] * (length - len(coords))
    kwargs["whens"], kwargs["coords"] = whens, coords
    if extended_data := kwargs.get("extended_data"):
        unusable = (None, _Unusable.INVALID)
        kept = [
            when not in unusable and coord not in unusable
            for when, coord in zip(whens, coords, strict=True)
        ]
        kwargs["extended_data"] = _select_array_values(extended_data, kept, sizes)


def _match_counts(
    kwargs: dict[str, Any],
    element: Element,
    *,
    strict: bool,
) -> None:
    """
    Give the parsed timestamps and coordinates the same length.

    Spare empty elements are ignored. If the numbers still differ this is an
    error, and when not strict they are matched by position, leaving out those
    without a partner.

    Parameters
    ----------
    kwargs : dict[str, Any]
        The keyword arguments of the track, which are modified.
    element : Element
        The gx:Track element, used in the error message.
    strict : bool
        Raise on an error instead of logging it.

    """
    whens = kwargs.get("whens", [])
    coords = kwargs.get("coords", [])
    if len(whens) == len(coords):
        return
    found = [when for when in whens if when is not None]
    positions = [coord for coord in coords if coord is not None]
    if len(found) in (len(positions), len(coords)):
        _skip_spare_empty(kwargs, found, positions)
        return
    handle_error(
        error=ValueError(f"{len(found)} when, {len(positions)} coord"),
        strict=strict,
        element=element,
        node=element,
        expected="equal numbers of when and coord",
    )
    _pad_positions(kwargs)


class Track(_Geometry):
    """
    A track describes how an object moves through the world over a given time period.

    This feature allows you to create one visible object in Google Earth
    (either a Point icon or a Model) that encodes multiple positions for the same object
    for multiple times. In Google Earth, the time slider allows the user to move the
    view through time, which animates the position of the object.

    Tracks are a more efficient mechanism for associating time data with visible
    Features, since you create only one Feature, which can be associated with multiple
    time elements as the object moves through space.

    https://developers.google.com/kml/documentation/kmlreference#gxtrack
    """

    _default_nsid = config.GX
    track_items: list[TrackItem]
    extended_data: "ExtendedData | None"

    def __init__(
        self,
        *,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        id: str | None = None,
        target_id: str | None = None,
        altitude_mode: AltitudeMode | None = None,
        track_items: Iterable[TrackItem] | None = None,
        whens: Iterable[KmlDateTime | None] | None = None,
        coords: Iterable[PointType | None] | None = None,
        angles: Iterable[PointType] | None = None,
        extended_data: "ExtendedData | None" = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a GX object.

        Parameters
        ----------
        ns : Optional[str], optional
            The namespace for the GX object, by default None
        name_spaces : Optional[Dict[str, str]], optional
            A dictionary of namespace prefixes and URIs, by default None
        id : Optional[str], optional
            The ID of the GX object, by default None
        target_id : Optional[str], optional
            The target ID of the GX object, by default None
        altitude_mode : Optional[AltitudeMode], optional
            The altitude mode of the GX object, by default None
        track_items : Optional[Iterable[TrackItem]], optional
            The track items of the GX object, by default None
        whens : Optional[Iterable[Optional[KmlDateTime]]], optional
            The timestamps of the track items, by default None. With as many
            timestamps as coordinates, a timestamp that is None leaves out its
            position, as a coordinate that is None does.
        coords : Optional[Iterable[Optional[PointType]]], optional
            The coordinates of the track items, by default None. A position
            that is None is left out, together with its timestamp, angles and
            array values. If there are more coordinates than timestamps and the
            others match the timestamps, the None entries are ignored.
        angles : Optional[Iterable[PointType]], optional
            The angles of the track items, by default None
        extended_data : Optional[ExtendedData], optional
            The extended data of the GX object, by default None
        **kwargs : Any, optional
            Additional keyword arguments.

        Raises
        ------
        ValueError
            If both `track_items` and `whens` or `coords` are specified, or if the
            numbers of `whens` and `coords` cannot be matched.

        """
        angles = list(angles) if angles else []
        if (whens or coords) and track_items:
            msg = "Cannot specify both geometry and track_items"
            raise ValueError(msg)
        if not track_items and (whens or coords):
            whens, coords, extended_data = _align_positions(
                list(whens or ()),
                list(coords or ()),
                extended_data,
            )
            # `whens`/`coords` form mandatory pairs (a track item always
            # needs a timestamp and a coordinate); `angles` may be shorter
            # and defaults to Angle()'s all-zero heading/tilt/roll.
            track_items = [
                TrackItem(
                    when=when,
                    coord=geo.Point(*coord),
                    angle=Angle(*angles[i]) if i < len(angles) else Angle(),
                )
                for i, (when, coord) in enumerate(zip(whens, coords, strict=True))
                if when is not None and coord is not None
            ]
        track_items = list(track_items) if track_items else []
        kept = [_has_coord(item) for item in track_items]
        if extended_data and not all(kept):
            extended_data = _select_array_values(extended_data, kept, {len(kept)})
        self.track_items = [item for item in track_items if _has_coord(item)]
        self.extended_data = extended_data
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            id=id,
            target_id=target_id,
            altitude_mode=altitude_mode,
            **kwargs,
        )

    @classmethod
    def _get_kwargs(
        cls,
        *,
        ns: str,
        name_spaces: dict[str, str] | None = None,
        element: Element,
        strict: bool,
    ) -> dict[str, Any]:
        """
        Match the timestamps and coordinates of the parsed elements.

        Parameters
        ----------
        ns : str
            The namespace.
        name_spaces : dict[str, str], optional
            The dictionary of namespace prefixes and URIs.
        element : Element
            The gx:Track element.
        strict : bool
            Raise on an invalid track instead of logging it.

        Returns
        -------
        dict[str, Any]
            The keyword arguments for the class constructor.

        """
        kwargs = super()._get_kwargs(
            ns=ns,
            name_spaces=name_spaces,
            element=element,
            strict=strict,
        )
        _match_counts(kwargs, element, strict=strict)
        for key in ("whens", "coords"):
            if key in kwargs:
                kwargs[key] = [
                    None if value is _Unusable.INVALID else value
                    for value in kwargs[key]
                ]
        return kwargs

    def __repr__(self) -> str:
        """
        Create a string representation for Track.

        Returns
        -------
        str
            The string representation of the Track object.

        """
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"id={self.id!r}, "
            f"target_id={self.target_id!r}, "
            f"altitude_mode={self.altitude_mode}, "
            f"track_items={self.track_items!r}, "
            f"extended_data={self.extended_data!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    @property
    def geometry(self) -> geo.LineString | None:
        """
        Get the geometry of the track.

        Returns
        -------
        Optional[geo.LineString]
            The geometry of the track.

        """
        return track_items_to_geometry(self.track_items)

    @property
    def whens(self) -> tuple[KmlDateTime, ...]:
        """
        Get the timestamps of the track items.

        Returns
        -------
        Tuple[KmlDateTime]
            The timestamps of the track items.

        """
        return tuple(item.when for item in self.track_items if _has_coord(item))

    @property
    def coords(self) -> tuple[PointType, ...]:
        """
        Get the coordinates of the track items.

        Returns
        -------
        Tuple[PointType]
            The coordinates of the track items.

        """
        return tuple(
            item.coord.coords[0]  # type: ignore[misc]
            for item in self.track_items
            if item.coord and item.coord.coords
        )

    @property
    def angles(self) -> tuple[PointType, ...]:
        """
        Get the angles of the track items.

        Returns
        -------
        Tuple[Angle]
            The angles of the track items.

        """
        return tuple(
            item.angle.coords
            for item in self.track_items
            if item.angle and _has_coord(item)
        )

    def __bool__(self) -> bool:
        """
        Check if the track has any track items.

        Returns
        -------
        bool
            True if the track has track items, False otherwise.

        """
        return bool(self.track_items)


registry.register(
    Track,
    item=RegistryItem(
        ns_ids=("gx", "kml", ""),
        classes=(AltitudeMode,),
        attr_name="altitude_mode",
        node_name="altitudeMode",
        get_kwarg=subelement_enum_kwarg,
        set_element=enum_subelement,
        default=AltitudeMode.clamp_to_ground,
    ),
)
registry.register(
    Track,
    item=RegistryItem(
        ns_ids=("kml", "gx", ""),
        classes=(KmlDateTime,),
        attr_name="whens",
        node_name="when",
        get_kwarg=track_whens_subelement_list_kwarg,
        set_element=datetime_subelement_list,
    ),
)
registry.register(
    Track,
    item=RegistryItem(
        ns_ids=("gx", ""),
        classes=(tuple,),
        attr_name="coords",
        node_name="coord",
        get_kwarg=track_coords_subelement_list_kwarg,
        set_element=coords_subelement_list,
    ),
)
registry.register(
    Track,
    item=RegistryItem(
        ns_ids=("gx", ""),
        classes=(tuple,),
        attr_name="angles",
        node_name="angles",
        get_kwarg=angles_subelement_list_kwarg,
        set_element=track_angles_subelement_list,
        default=(0.0, 0.0, 0.0),
    ),
)

# To avoids circular imports,
# ExtendedData registration is performed in registry_setup.py.


def tracks_to_geometry(tracks: Iterable[Track]) -> geo.MultiLineString:
    """
    Convert a collection of tracks to a MultiLineString geometry.

    Args:
    ----
        tracks : Iterable[Track]
            A collection of tracks.

    Returns:
    -------
        geo.MultiLineString
            A MultiLineString geometry representing the tracks.

    """
    return geo.MultiLineString.from_linestrings(
        *[track.geometry for track in tracks if track.geometry],
    )


class MultiTrack(_Geometry):
    """
    A MultiTrack is a collection of tracks.

    A multi-track element is used to combine multiple track elements into a single
    conceptual unit. For example, suppose you collect GPS data for a day's bike ride
    that includes several rest stops and a stop for lunch. Because of the interruptions
    in time, one bike ride might appear as four different tracks when the times and
    positions are plotted.
    Grouping these <gx:Track> elements into one <gx:MultiTrack> container causes them to
    be displayed in Google Earth as sections of a single path.
    When the icon reaches the end of one segment, it moves to the beginning of the next
    segment.
    The <gx:interpolate> element specifies whether to stop at the end of one track and
    jump immediately to the start of the next one, or to interpolate the missing values
    between the two tracks.
    """

    _default_nsid = config.GX
    tracks: list[Track]

    def __init__(
        self,
        *,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        id: str | None = None,
        target_id: str | None = None,
        altitude_mode: AltitudeMode | None = None,
        tracks: Iterable[Track] | None = None,
        interpolate: bool | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a GX object.

        Args:
        ----
            ns (Optional[str]): The namespace for the GX object.
            name_spaces (Optional[Dict[str, str]]): The dictionary of namespace prefixes
                and URIs.
            id (Optional[str]): The ID of the GX object.
            target_id (Optional[str]): The target ID of the GX object.
            altitude_mode (Optional[AltitudeMode]): The altitude mode of the GX object.
            geometry (Optional[geo.MultiLineString]): The geometry of the GX object.
            tracks (Optional[Iterable[Track]]): The tracks of the GX object.
            interpolate (Optional[bool]): The interpolate flag of the GX object.
            **kwargs (Any): Additional keyword arguments.

        Raises:
        ------
            ValueError: If both geometry and tracks are specified.

        """
        self.tracks = [t for t in tracks if t] if tracks else []
        self.interpolate = interpolate
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            id=id,
            target_id=target_id,
            altitude_mode=altitude_mode,
            **kwargs,
        )

    def __repr__(self) -> str:
        """Create a string (c)representation for MultiTrack."""
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"id={self.id!r}, "
            f"target_id={self.target_id!r}, "
            f"altitude_mode={self.altitude_mode}, "
            f"tracks={self.tracks!r}, "
            f"interpolate={self.interpolate!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    @property
    def geometry(self) -> geo.MultiLineString | None:
        """
        Get the geometry of the gx object.

        Returns
        -------
            Optional[geo.MultiLineString]: The geometry of the gx object.

        """
        return tracks_to_geometry(self.tracks)

    def __bool__(self) -> bool:
        """
        Check if the object has any tracks.

        Returns
        -------
        bool
            True if the object has tracks, False otherwise.

        """
        return bool(self.tracks)


registry.register(
    MultiTrack,
    item=RegistryItem(
        ns_ids=("gx", "kml"),
        classes=(AltitudeMode,),
        attr_name="altitude_mode",
        node_name="altitudeMode",
        get_kwarg=subelement_enum_kwarg,
        set_element=enum_subelement,
        default=AltitudeMode.clamp_to_ground,
    ),
)
registry.register(
    MultiTrack,
    item=RegistryItem(
        ns_ids=("gx",),
        classes=(bool,),
        attr_name="interpolate",
        node_name="interpolate",
        get_kwarg=subelement_bool_kwarg,
        set_element=bool_subelement,
    ),
)
registry.register(
    MultiTrack,
    item=RegistryItem(
        ns_ids=("gx",),
        classes=(Track,),
        attr_name="tracks",
        node_name="gx:Track",
        get_kwarg=xml_subelement_list_kwarg,
        set_element=xml_subelement_list,
    ),
)
