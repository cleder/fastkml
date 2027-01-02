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

from collections.abc import Iterable
from typing import TYPE_CHECKING
from typing import Any

import pygeoif.geometry as geo
from pygeoif.types import PointType

from fastkml import config
from fastkml.abstract_geometry import _Geometry
from fastkml.enums import AltitudeMode
from fastkml.gx._positions import Angle
from fastkml.gx._positions import TrackItem
from fastkml.gx._positions import build_positions
from fastkml.gx._positions import is_position
from fastkml.gx._positions import read_positions
from fastkml.gx._positions import select_array_values
from fastkml.gx._positions import write_positions
from fastkml.helpers import bool_subelement
from fastkml.helpers import enum_subelement
from fastkml.helpers import subelement_bool_kwarg
from fastkml.helpers import subelement_enum_kwarg
from fastkml.helpers import xml_subelement_list
from fastkml.helpers import xml_subelement_list_kwarg
from fastkml.registry import RegistryItem
from fastkml.registry import registry
from fastkml.times import KmlDateTime
from fastkml.types import Element

if TYPE_CHECKING:
    from fastkml.data import ExtendedData


__all__ = [
    "Angle",
    "MultiTrack",
    "Track",
    "TrackItem",
    "track_items_to_geometry",
    "tracks_to_geometry",
]


def _default_state(state: dict[str, Any]) -> dict[str, Any]:
    """Return an object's state with an unset altitude mode as the KML default."""
    if state.get("altitude_mode") is None:
        return {**state, "altitude_mode": AltitudeMode.clamp_to_ground}
    return state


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
        *[item.coord for item in track_items if item.coord],
    )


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
        altitude_mode: AltitudeMode | str | None = None,
        track_items: Iterable[TrackItem] | None = None,
        whens: Iterable[KmlDateTime | None] | None = None,
        coords: Iterable[PointType | None] | None = None,
        angles: Iterable[PointType | None] | None = None,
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
        altitude_mode : AltitudeMode or str, optional
            The altitude mode of the GX object, by default None
        track_items : Optional[Iterable[TrackItem]], optional
            The track items of the GX object, by default None
        whens : Optional[Iterable[Optional[KmlDateTime]]], optional
            The timestamps of the track items, by default None. There must be
            as many timestamps as coordinates. A timestamp that is None leaves out
            its position, together with its angles and array values.
        coords : Optional[Iterable[Optional[PointType]]], optional
            The coordinates of the track items, by default None. None means
            that there is no coordinate for that time.
        angles : Optional[Iterable[Optional[PointType]]], optional
            The angles of the track items, by default None. None means that
            there is no angle for that time. If given, there must be one for
            every timestamp.
        extended_data : Optional[ExtendedData], optional
            The extended data of the GX object, by default None
        **kwargs : Any, optional
            Additional keyword arguments.

        Raises
        ------
        ValueError
            If `track_items` and `whens`, `coords` or `angles` are specified, or if the
            numbers of `whens`, `coords` and given `angles` differ.

        """
        if track_items and any((whens, coords, angles)):
            msg = "Cannot specify both track_items and whens, coords or angles"
            raise ValueError(msg)
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            id=id,
            target_id=target_id,
            altitude_mode=altitude_mode,
            **kwargs,
        )
        self.track_items, filters = build_positions(
            track_items=track_items,
            whens=whens,
            coords=coords,
            angles=angles,
        )
        self.extended_data = select_array_values(extended_data, filters)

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
        Remove the array values of the positions which the parser left out.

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
        filters = kwargs.pop("array_filters", [])
        if "extended_data" in kwargs:
            kwargs["extended_data"] = select_array_values(
                kwargs["extended_data"],
                filters,
            )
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
            f"altitude_mode={self.altitude_mode!r}, "
            f"track_items={self.track_items!r}, "
            f"extended_data={self.extended_data!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    def __eq__(self, other: object) -> bool:
        """Check equality, treating an unset altitude mode as the KML default."""
        if self.__class__ is not other.__class__:
            return False
        return _default_state(self.__dict__) == _default_state(other.__dict__)

    __hash__ = None  # type: ignore[assignment]

    @property
    def geometry(self) -> geo.LineString | None:
        """
        Get the geometry of the track.

        Returns
        -------
        Optional[geo.LineString]
            The geometry of the track.

        """
        return track_items_to_geometry(
            item for item in self.track_items if is_position(item)
        )

    @property
    def whens(self) -> tuple[KmlDateTime, ...]:
        """
        Get the timestamps of the track items.

        Returns
        -------
        Tuple[KmlDateTime]
            The timestamps of the track items.

        """
        return tuple(item.when for item in self.track_items if is_position(item))

    @property
    def coords(self) -> tuple[PointType | None, ...]:
        """
        Get the coordinates of the track items.

        Returns
        -------
        Tuple[Optional[PointType]]
            One entry per position, None if it has no coordinate.

        """
        return tuple(
            item.coord_values for item in self.track_items if is_position(item)
        )

    @property
    def angles(self) -> tuple[PointType | None, ...]:
        """
        Get the angles of the track items.

        Returns
        -------
        Tuple[Optional[PointType]]
            One entry per position, None if it has no angle.

        """
        return tuple(
            item.angle_values for item in self.track_items if is_position(item)
        )

    def __bool__(self) -> bool:
        """
        Check if the track has any track items.

        Returns
        -------
        bool
            True if the track has track items, False otherwise.

        """
        return any(is_position(item) for item in self.track_items)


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
        ns_ids=("gx",),
        classes=(KmlDateTime,),
        attr_name="track_items",
        node_name="coord",
        get_kwarg=read_positions,
        set_element=write_positions,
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
        altitude_mode: AltitudeMode | str | None = None,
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
            altitude_mode (AltitudeMode or str, optional): A KML altitude mode.
            geometry (Optional[geo.MultiLineString]): The geometry of the GX object.
            tracks (Optional[Iterable[Track]]): The tracks of the GX object.
            interpolate (Optional[bool]): The interpolate flag of the GX object.
            **kwargs (Any): Additional keyword arguments.

        Raises:
        ------
            ValueError: If both geometry and tracks are specified.

        """
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            id=id,
            target_id=target_id,
            altitude_mode=altitude_mode,
            **kwargs,
        )
        self.tracks = [t for t in tracks if t] if tracks else []
        self.interpolate = interpolate

    def __repr__(self) -> str:
        """Create a string (c)representation for MultiTrack."""
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"id={self.id!r}, "
            f"target_id={self.target_id!r}, "
            f"altitude_mode={self.altitude_mode!r}, "
            f"tracks={self.tracks!r}, "
            f"interpolate={self.interpolate!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    def __eq__(self, other: object) -> bool:
        """Check equality using the KML defaults for altitude mode and interpolation."""
        if self.__class__ is not other.__class__:
            return False
        self_state = _default_state(self.__dict__)
        other_state = _default_state(other.__dict__)
        if self_state.get("interpolate") is None:
            self_state = {**self_state, "interpolate": False}
        if other_state.get("interpolate") is None:
            other_state = {**other_state, "interpolate": False}
        return self_state == other_state

    __hash__ = None  # type: ignore[assignment]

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
