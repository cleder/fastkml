# Copyright (C) 2012 - 2024 Christian Ledermann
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
Classes and functions for working with geometries in KML files.

The classes in this module represent different types of geometries, such as points,
lines, polygons, and multi-geometries.
These geometries can be used to define the shape and location of features in KML files.

The module also provides functions for handling coordinates and extracting them from XML
elements.

"""

import logging
import math
import re
from collections.abc import Iterable
from collections.abc import Sequence
from copy import copy
from functools import partial
from functools import singledispatch
from typing import Any
from typing import ClassVar
from typing import Final
from typing import NoReturn
from typing import cast

import pygeoif.geometry as geo
from pygeoif.exceptions import DimensionError
from pygeoif.factories import shape
from pygeoif.types import GeoCollectionType
from pygeoif.types import GeoType
from pygeoif.types import LineType

from fastkml import config
from fastkml.abstract_geometry import _Geometry
from fastkml.base import _XMLObject
from fastkml.enums import AltitudeMode
from fastkml.enums import Verbosity
from fastkml.exceptions import GeometryError
from fastkml.exceptions import KMLParseError
from fastkml.exceptions import KMLWriteError
from fastkml.gx.track import MultiTrack
from fastkml.gx.track import Track
from fastkml.helpers import bool_subelement
from fastkml.helpers import enum_subelement
from fastkml.helpers import subelement_bool_kwarg
from fastkml.helpers import subelement_enum_kwarg
from fastkml.helpers import xml_subelement
from fastkml.helpers import xml_subelement_kwarg
from fastkml.helpers import xml_subelement_list
from fastkml.helpers import xml_subelement_list_kwarg
from fastkml.helpers import xml_subelement_list_kwarg_ordered
from fastkml.kml_base import _BaseObject
from fastkml.registry import RegistryItem
from fastkml.registry import registry
from fastkml.types import Element

__all__ = [
    "Coordinates",
    "InnerBoundaryIs",
    "LineString",
    "LinearRing",
    "MultiGeometry",
    "OuterBoundaryIs",
    "Point",
    "Polygon",
    "create_kml_geometry",
    "create_multigeometry",
]


logger = logging.getLogger(__name__)

GeometryType = geo.Polygon | geo.LineString | geo.LinearRing | geo.Point
MultiGeometryType = (
    geo.MultiPoint | geo.MultiLineString | geo.MultiPolygon | geo.GeometryCollection
)
AnyGeometryType = GeometryType | MultiGeometryType

MsgMutualExclusive: Final = "Geometry and kml coordinates are mutually exclusive"

xml_attrs = {"ns", "name_spaces", "id", "target_id"}


def handle_invalid_geometry_error(
    *,
    error: Exception,
    element: Element,
    strict: bool,
) -> None:
    """
    Handle an invalid geometry error.

    Args:
    ----
        error (Exception): The exception that occurred.
        element (Element): The XML element that caused the error.
        strict (bool): Flag indicating whether to raise an exception or not.

    Returns:
    -------
        None

    Raises:
    ------
        KMLParseError: If `strict` is True, raise a KMLParseError.

    """
    error_in_xml = config.etree.tostring(
        element,
        encoding="UTF-8",
    ).decode(
        "UTF-8",
    )
    msg = f"Invalid coordinates in '{error_in_xml}' caused by '{error}'"
    logger.error(msg)
    if strict:
        raise KMLParseError(msg) from error


def _format_coordinates(coords: Any, *, precision: int | None) -> str:
    """
    Format coordinates as a KML coordinates string.

    Args:
    ----
        coords: The coordinate tuples to format.
        precision (Optional[int]): The precision of the coordinate values.

    Returns:
    -------
        str: The formatted coordinates string.

    Raises:
    ------
        KMLWriteError: If the coordinates have invalid dimensions.

    """
    if not coords or {len(coord) for coord in coords} not in ({2}, {3}):
        msg = f"Invalid dimensions in coordinates '{coords}'"
        raise KMLWriteError(msg)
    if precision is None:
        tuples = (",".join(str(c) for c in coord) for coord in coords)
    else:
        tuples = (",".join(f"{c:.{precision}f}" for c in coord) for coord in coords)
    return " ".join(tuples)


def coordinates_subelement(
    obj: _XMLObject,
    *,
    element: Element,
    attr_name: str,
    node_name: str,  # noqa: ARG001
    precision: int | None,
    verbosity: Verbosity | None,  # noqa: ARG001
    default: Any,  # noqa: ARG001
) -> None:
    """
    Set the value of an attribute from a subelement with a text node.

    Args:
    ----
        obj (_XMLObject): The object from which to retrieve the attribute value.
        element (Element): The parent element to add the subelement to.
        attr_name (str): The name of the attribute to retrieve the value from.
        node_name (str): The name of the subelement to create.
        precision (Optional[int]): The precision of the attribute value.
        verbosity (Optional[Verbosity]): The verbosity level.
        default (Any): The default value of the attribute (unused).

    Returns:
    -------
        None

    """
    if getattr(obj, attr_name, None):
        coords = getattr(obj, attr_name)
        element.text = _format_coordinates(coords, precision=precision)


def _check_tuples(coords: Sequence[tuple[float, ...]]) -> None:
    """
    Check that the tuples of a ``coordinates`` element can form a geometry.

    Raises
    ------
        ValueError: If the tuples do not all have two or all have three values,
            or if a value is infinite.

    NaN is accepted: pygeoif leaves such a point out of a line, which keeps the
    rest of a path with a gap in its altitude.

    """
    if {len(coord) for coord in coords} not in (set(), {2}, {3}):
        msg = "Coordinates need either two or three values in every tuple"
        raise ValueError(msg)
    if any(math.isinf(value) for coord in coords for value in coord):
        msg = "Coordinates cannot be infinite"
        raise ValueError(msg)


def _is_unusable(geometry: "Point | LineString | Polygon") -> bool:
    """Check if there are coordinates which do not form a geometry."""
    if isinstance(geometry, Polygon):
        boundary = geometry.outer_boundary
        if boundary is None or boundary.kml_geometry is None:
            return False
        geometry = boundary.kml_geometry
    return bool(geometry.kml_coordinates) and geometry.geometry is None


def subelement_coordinates_kwarg(
    *,
    element: Element,
    ns: str,  # noqa: ARG001
    name_spaces: dict[str, str],  # noqa: ARG001
    node_name: str,  # noqa: ARG001
    kwarg: str,
    classes: tuple[type[object], ...],  # noqa: ARG001
    strict: bool,
) -> dict[str, LineType]:
    """
    Extract coordinates from a subelement and returns them as a dictionary.

    Args:
    ----
        element (Element): The XML element containing the coordinates.
        ns (str): The namespace of the XML element.
        name_spaces (Dict[str, str]): A dictionary mapping namespace prefixes to URIs.
        node_name (str): The name of the XML node containing the coordinates.
        kwarg (str): The name of the keyword argument to store the coordinates.
        classes (Tuple[Type[object], ...]): A tuple of known types for validation.
        strict (bool): A flag indicating whether to raise an error for invalid geometry.

    Returns:
    -------
        Dict[str, LineType]: A dictionary containing the extracted coordinates.

    Raises:
    ------
        ValueError: If the coordinates are not in the expected format.

    """
    try:
        latlons = re.sub(r", +", ",", element.text.strip()).split()
    except AttributeError:
        return {}
    try:
        coords = [tuple(float(c) for c in latlon.split(",")) for latlon in latlons]
        _check_tuples(coords)
        return {kwarg: cast("LineType", coords)}
    except ValueError as error:
        handle_invalid_geometry_error(
            error=error,
            element=element,
            strict=strict,
        )
        return {}


class Coordinates(_XMLObject):
    """
    Represents a set of coordinates in decimal degrees.

    Attributes
    ----------
        coords (LineType): A list of tuples representing the coordinates.
            Each coord consists of floating point values for
            longitude, latitude, and altitude.
            The altitude component is optional.
            Coordinates are expressed in decimal degrees only.

    """

    _default_nsid = config.KML
    coords: LineType

    def __init__(
        self,
        *,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        coords: LineType | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a Geometry object.

        Parameters
        ----------
        ns : str, optional
            The namespace for the element.
        name_spaces : dict, optional
            A dictionary of namespace prefixes and URIs.
        coords : LineType, optional
            The coordinates of the geometry.
        **kwargs : dict
            Additional keyword arguments.

        """
        super().__init__(ns=ns, name_spaces=name_spaces, **kwargs)
        self.coords = coords or []

    def __repr__(self) -> str:
        """Create a string (c)representation for Coordinates."""
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"coords={self.coords!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    def __bool__(self) -> bool:
        """
        Check if the geometry has any coordinates.

        Returns
        -------
        bool
            True if the geometry has coordinates, False otherwise.

        """
        return bool(self.coords)

    @classmethod
    def get_tag_name(cls) -> str:
        """Return the tag name."""
        return cls.__name__.lower()


registry.register(
    Coordinates,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(object,),
        attr_name="coords",
        node_name="coordinates",
        get_kwarg=subelement_coordinates_kwarg,
        set_element=coordinates_subelement,
    ),
)


class _CoordinatesGeometry(_Geometry):
    """A geometry which is defined by a ``coordinates`` element."""

    # whether rejected coordinates stay on the object if not ``strict``
    _keeps_rejected_coordinates: ClassVar[bool] = False

    @classmethod
    def _coordinates_error(cls, coords: LineType) -> str | None:
        """Describe why the coordinates do not suit this geometry."""

    @classmethod
    def _get_kwargs(
        cls,
        *,
        ns: str,
        name_spaces: dict[str, str] | None = None,
        element: Element,
        strict: bool,
    ) -> dict[str, Any]:
        """Check that the coordinates suit this geometry."""
        kwargs = super()._get_kwargs(
            ns=ns,
            name_spaces=name_spaces,
            element=element,
            strict=strict,
        )
        coordinates = kwargs.get("kml_coordinates")
        if coordinates and (error := cls._coordinates_error(coordinates.coords)):
            handle_invalid_geometry_error(
                error=ValueError(error),
                element=element,
                strict=strict,
            )
            if not cls._keeps_rejected_coordinates:
                del kwargs["kml_coordinates"]
        return kwargs


class Point(_CoordinatesGeometry):
    """
    A geographic location defined by longitude, latitude, and (optional) altitude.

    When a Point is contained by a Placemark, the point itself determines the position
    of the Placemark's name and icon.
    When a Point is extruded, it is connected to the ground with a line.
    This "tether" uses the current LineStyle.

    https://developers.google.com/kml/documentation/kmlreference#point
    """

    extrude: bool | None
    kml_coordinates: Coordinates | None

    def __init__(
        self,
        *,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        id: str | None = None,
        target_id: str | None = None,
        extrude: bool | None = None,
        altitude_mode: AltitudeMode | None = None,
        geometry: geo.Point | None = None,
        kml_coordinates: Coordinates | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a Point object.

        Args:
        ----
            ns (Optional[str]): The namespace for the element.
            name_spaces (Optional[Dict[str, str]]): The namespace dictionary for the
            element.
            id (Optional[str]): The ID of the element.
            target_id (Optional[str]): The target ID of the element.
            extrude (Optional[bool]): Whether to extrude the geometry.
            altitude_mode (Optional[AltitudeMode]): The altitude mode of the geometry.
            geometry (Optional[geo.Point]): The geometry object.
            kml_coordinates (Optional[Coordinates]): The KML coordinates of the point.
            **kwargs (Any): Additional keyword arguments.

        Raises:
        ------
            GeometryError: If both `geometry` and `kml_coordinates` are provided.

        """
        if geometry is not None and kml_coordinates is not None:
            raise GeometryError(MsgMutualExclusive)
        if kml_coordinates is None and geometry:
            # geo.Point.coords is `tuple[PointType] | tuple[()]`, always a
            # single homogeneous 2- or 3-tuple, but not expressible as such
            # in pygeoif's types.
            kml_coordinates = (
                Coordinates(coords=cast("LineType", geometry.coords))
                if geometry
                else None
            )
        self.kml_coordinates = kml_coordinates
        self.extrude = extrude
        kwargs.pop("tessellate", None)
        super().__init__(
            ns=ns,
            id=id,
            name_spaces=name_spaces,
            target_id=target_id,
            altitude_mode=altitude_mode,
            **kwargs,
        )

    def __repr__(self) -> str:
        """
        Return a string representation of the Point object.

        Returns
        -------
            str: The string representation of the Point object.

        """
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"id={self.id!r}, "
            f"target_id={self.target_id!r}, "
            f"extrude={self.extrude!r}, "
            f"altitude_mode={self.altitude_mode}, "
            f"kml_coordinates={self.kml_coordinates!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    def __bool__(self) -> bool:
        """
        Check if the Point object has a valid geometry.

        Returns
        -------
            bool: True if the Point object has a valid geometry, False otherwise.

        """
        return bool(self.geometry)

    def __eq__(self, other: object) -> bool:
        """
        Check if the Point objects are equal.

        A Point with coordinates which do not form a geometry is equal to nothing.
        """
        if isinstance(other, Point):
            if _is_unusable(self) or _is_unusable(other):
                return False
            return all(
                getattr(self, attr) == getattr(other, attr)
                for attr in (
                    "extrude",
                    "altitude_mode",
                    "geometry",
                    *xml_attrs,
                    *self._get_splat(),
                )
            )
        return super().__eq__(other)

    __hash__ = None  # type: ignore[assignment]

    @classmethod
    def _coordinates_error(cls, coords: LineType) -> str | None:
        """Report more than one tuple, which would be ignored."""
        return "A Point needs exactly one coordinate tuple" if len(coords) > 1 else None

    @property
    def geometry(self) -> geo.Point | None:
        """
        Get the geometry object of the Point.

        Returns
        -------
            Optional[geo.Point]: The geometry object of the Point,
            or None if it doesn't exist.

        """
        if not self.kml_coordinates:
            return None
        try:
            return geo.Point.from_coordinates(self.kml_coordinates.coords)
        except (DimensionError, TypeError):
            return None


registry.register(
    Point,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(bool,),
        attr_name="extrude",
        node_name="extrude",
        get_kwarg=subelement_bool_kwarg,
        set_element=bool_subelement,
        default=False,
    ),
)
registry.register(
    Point,
    item=RegistryItem(
        ns_ids=("kml", "gx", ""),
        classes=(AltitudeMode,),
        attr_name="altitude_mode",
        node_name="altitudeMode",
        get_kwarg=subelement_enum_kwarg,
        set_element=enum_subelement,
        default=AltitudeMode.clamp_to_ground,
    ),
)
registry.register(
    Point,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(Coordinates,),
        attr_name="kml_coordinates",
        node_name="coordinates",
        get_kwarg=xml_subelement_kwarg,
        set_element=xml_subelement,
    ),
)


class LineString(_CoordinatesGeometry):
    """
    Defines a connected set of line segments.

    Use <LineStyle> to specify the color, color mode, and width of the line.
    When a LineString is extruded, the line is extended to the ground, forming a polygon
    that looks somewhat like a wall or fence.
    For extruded LineStrings, the line itself uses the current LineStyle, and the
    extrusion uses the current PolyStyle.
    See the KML Tutorial for examples of LineStrings (or paths).

    https://developers.google.com/kml/documentation/kmlreference#linestring
    """

    extrude: bool | None
    tessellate: bool | None
    kml_coordinates: Coordinates | None

    def __init__(
        self,
        *,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        id: str | None = None,
        target_id: str | None = None,
        extrude: bool | None = None,
        tessellate: bool | None = None,
        altitude_mode: AltitudeMode | None = None,
        geometry: geo.LineString | None = None,
        kml_coordinates: Coordinates | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a LineString object.

        Args:
        ----
            ns (Optional[str]): The namespace of the element.
            name_spaces (Optional[Dict[str, str]]): The namespaces used in the element.
            id (Optional[str]): The ID of the element.
            target_id (Optional[str]): The target ID of the element.
            extrude (Optional[bool]): Whether to extrude the geometry.
            tessellate (Optional[bool]): Whether to tessellate the geometry.
            altitude_mode (Optional[AltitudeMode]): The altitude mode of the geometry.
            geometry (Optional[geo.LineString]): The LineString geometry.
            kml_coordinates (Optional[Coordinates]): The coordinates of the geometry.
            **kwargs (Any): Additional keyword arguments.

        Raises:
        ------
            GeometryError: If both `geometry` and `kml_coordinates` are provided.

        """
        if geometry is not None and kml_coordinates is not None:
            raise GeometryError(MsgMutualExclusive)
        if kml_coordinates is None:
            kml_coordinates = Coordinates(coords=geometry.coords) if geometry else None
        self.kml_coordinates = kml_coordinates
        self.extrude = extrude
        self.tessellate = tessellate
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            id=id,
            target_id=target_id,
            altitude_mode=altitude_mode,
            **kwargs,
        )

    def __repr__(self) -> str:
        """Create a string (c)representation for LineString."""
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"id={self.id!r}, "
            f"target_id={self.target_id!r}, "
            f"extrude={self.extrude!r}, "
            f"tessellate={self.tessellate!r}, "
            f"altitude_mode={self.altitude_mode}, "
            f"kml_coordinates={self.kml_coordinates!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    def __bool__(self) -> bool:
        """
        Check if the LineString object is non-empty.

        Returns
        -------
            bool: True if the LineString object is non-empty, False otherwise.

        """
        return bool(self.geometry)

    def __eq__(self, other: object) -> bool:
        """
        Check if the LineString objects are equal.

        A LineString with coordinates which do not form a geometry is equal to
        nothing.
        """
        if isinstance(other, LineString):
            if _is_unusable(self) or _is_unusable(other):
                return False
            return all(
                getattr(self, attr) == getattr(other, attr)
                for attr in (
                    "extrude",
                    "tessellate",
                    "geometry",
                    *xml_attrs,
                    *self._get_splat(),
                )
            )
        return super().__eq__(other)

    __hash__ = None  # type: ignore[assignment]

    _keeps_rejected_coordinates = True

    @classmethod
    def _coordinates_error(cls, coords: LineType) -> str | None:
        """Report too few points."""
        if cls._is_too_short(coords):
            return f"Too few coordinates for a {cls.__name__}"
        return None

    @classmethod
    def _is_too_short(cls, coords: LineType) -> bool:
        """
        Check if there are fewer than the two points of a line.

        pygeoif removes repeated and NaN points, so these do not count.
        """
        return len(geo.LineString.from_coordinates(coords).coords) < 2  # noqa: PLR2004

    @property
    def geometry(self) -> geo.LineString | None:
        """
        Get the LineString geometry.

        Returns
        -------
            Optional[geo.LineString]: The LineString geometry, or None if it doesn't
            exist.

        """
        if not self.kml_coordinates:
            return None
        try:
            return geo.LineString.from_coordinates(self.kml_coordinates.coords)
        except (DimensionError, TypeError):
            return None


registry.register(
    LineString,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(bool,),
        attr_name="extrude",
        node_name="extrude",
        get_kwarg=subelement_bool_kwarg,
        set_element=bool_subelement,
        default=False,
    ),
)
registry.register(
    LineString,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(bool,),
        attr_name="tessellate",
        node_name="tessellate",
        get_kwarg=subelement_bool_kwarg,
        set_element=bool_subelement,
        default=False,
    ),
)
registry.register(
    LineString,
    item=RegistryItem(
        ns_ids=("kml", "gx", ""),
        classes=(AltitudeMode,),
        attr_name="altitude_mode",
        node_name="altitudeMode",
        get_kwarg=subelement_enum_kwarg,
        set_element=enum_subelement,
        default=AltitudeMode.clamp_to_ground,
    ),
)
registry.register(
    LineString,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(Coordinates,),
        attr_name="kml_coordinates",
        node_name="coordinates",
        get_kwarg=xml_subelement_kwarg,
        set_element=xml_subelement,
    ),
)


class LinearRing(LineString):
    """
    Defines a closed line string, typically the outer boundary of a Polygon.

    Optionally, a LinearRing can also be used as the inner boundary of a Polygon to
    create holes in the Polygon.
    A Polygon can contain multiple <LinearRing> elements used as inner boundaries.

    https://developers.google.com/kml/documentation/kmlreference#linearring
    """

    def __init__(
        self,
        *,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        id: str | None = None,
        target_id: str | None = None,
        extrude: bool | None = None,
        tessellate: bool | None = None,
        altitude_mode: AltitudeMode | None = None,
        geometry: geo.LinearRing | None = None,
        kml_coordinates: Coordinates | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a Geometry object.

        Parameters
        ----------
        ns : str, optional
            The namespace for the element.
        name_spaces : dict[str, str], optional
            A dictionary of namespace prefixes and URIs.
        id : str, optional
            The ID of the element.
        target_id : str, optional
            The target ID of the element.
        extrude : bool, optional
            Whether to extrude the geometry.
        tessellate : bool, optional
            Whether to tessellate the geometry.
        altitude_mode : AltitudeMode, optional
            The altitude mode of the geometry.
        geometry : geo.LinearRing, optional
            The geometry object.
        kml_coordinates : Coordinates, optional
            The KML coordinates.
        **kwargs : Any
            Additional keyword arguments.

        Returns
        -------
        None

        """
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            id=id,
            target_id=target_id,
            extrude=extrude,
            tessellate=tessellate,
            altitude_mode=altitude_mode,
            geometry=geometry,
            kml_coordinates=kml_coordinates,
            **kwargs,
        )

    @classmethod
    def _is_too_short(cls, coords: LineType) -> bool:
        """Check if there are fewer than four points once the ring is closed."""
        return len(geo.LinearRing.from_coordinates(coords).coords) < 4  # noqa: PLR2004

    @property
    def geometry(self) -> geo.LinearRing | None:
        """
        Get the geometry of the LinearRing.

        Returns
        -------
            Optional[geo.LinearRing]: The geometry of the LinearRing,
            or None if kml_coordinates is not set or does not describe a ring.

        """
        if not self.kml_coordinates:
            return None
        try:
            return cast(
                "geo.LinearRing",
                geo.LinearRing.from_coordinates(self.kml_coordinates.coords),
            )
        except (DimensionError, TypeError):
            return None


class BoundaryIs(_XMLObject):
    """
    Represents the inner or outer boundary of a polygon in KML.

    Attributes
    ----------
    kml_geometry : Optional[LinearRing]
        The KML geometry representing the outer boundary.

    """

    _default_nsid = config.KML
    kml_geometry: LinearRing | None

    def __init__(
        self,
        *,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        geometry: geo.LinearRing | None = None,
        kml_geometry: LinearRing | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a Boundary object.

        Parameters
        ----------
        ns : str, optional
            The namespace for the KML element.
        name_spaces : dict, optional
            A dictionary of namespace prefixes and URIs.
        geometry : fastkml.geometry.LinearRing, optional
            The geometry object.
        kml_geometry : fastkml.geometry.LinearRing, optional
            The KML geometry object.
        **kwargs : Any
            Additional keyword arguments.

        Raises
        ------
        GeometryError
            If both `geometry` and `kml_geometry` are provided.

        Notes
        -----
        If `kml_geometry` is not provided, it will be created based on the `geometry`
        parameter.

        """
        if geometry is not None and kml_geometry is not None:
            raise GeometryError(MsgMutualExclusive)
        if kml_geometry is None:
            kml_geometry = (
                LinearRing(ns=ns, name_spaces=name_spaces, geometry=geometry)
                if geometry
                else None
            )
        self.kml_geometry = kml_geometry
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            **kwargs,
        )

    def __bool__(self) -> bool:
        """
        Check if the OuterBoundaryIs object is valid.

        Returns
        -------
        bool
            True if the object has a valid geometry, False otherwise.

        """
        return bool(self.geometry)

    def __repr__(self) -> str:
        """Create a string (c)representation for OuterBoundaryIs."""
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"kml_geometry={self.kml_geometry!r}, "
            f"**{self._get_splat()},"
            ")"
        )

    @property
    def geometry(self) -> geo.LinearRing | None:
        """
        Get the geometry of the OuterBoundaryIs object.

        Returns
        -------
        Optional[geo.LinearRing]
            The geometry object representing the outer boundary.

        """
        return self.kml_geometry.geometry if self.kml_geometry else None


class OuterBoundaryIs(BoundaryIs):
    """Represents the outer boundary of a polygon in KML."""

    @classmethod
    def get_tag_name(cls) -> str:
        """
        Get the tag name for the OuterBoundaryIs object.

        Returns
        -------
        str
            The tag name.

        """
        return "outerBoundaryIs"


class InnerBoundaryIs(BoundaryIs):
    """Represents the inner boundary of a polygon in KML."""

    @classmethod
    def get_tag_name(cls) -> str:
        """Return the tag name of the element."""
        return "innerBoundaryIs"


@singledispatch
def _geometry_for_write(geometry: _XMLObject) -> _XMLObject | None:
    """Use the usual XML child filter unless a geometry needs special handling."""
    return geometry or None


@_geometry_for_write.register
def _coordinates_for_write(geometry: Point | LineString) -> Point | LineString | None:
    """Keep a point, line or ring even when pygeoif drops every coordinate."""
    if not geometry.kml_coordinates:
        return geometry
    geom = geometry.geometry
    if geom is None:
        return None
    if geom:
        return geometry
    # All points contained NaN. Keep the raw tuples on the original object.
    empty = copy(geometry)
    empty.kml_coordinates = None
    return empty


@_geometry_for_write.register
def _boundary_for_write(boundary: BoundaryIs) -> BoundaryIs | None:
    """Keep a boundary only if it has a ring, even an empty one."""
    ring = boundary.kml_geometry
    return boundary if ring is not None and not _is_unusable(ring) else None


geometry_subelement = partial(xml_subelement, prepare=_geometry_for_write)


registry.register(
    BoundaryIs,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(LinearRing,),
        attr_name="kml_geometry",
        node_name="LinearRing",
        get_kwarg=xml_subelement_kwarg,
        set_element=geometry_subelement,
    ),
)


class Polygon(_Geometry):
    """
    A Polygon is defined by an outer boundary and 0 or more inner boundaries.

    The boundaries, in turn, are defined by LinearRings.
    When a Polygon is extruded, its boundaries are connected to the ground to form
    additional polygons, which gives the appearance of a building or a box.
    Extruded Polygons use <PolyStyle> for their color, color mode, and fill.

    The <coordinates> for polygons must be specified in counterclockwise order.

    The outer boundary is represented by the `outer_boundary` attribute,
    which is an instance of the `OuterBoundaryIs` class.
    The inner boundaries are represented by the `inner_boundaries` attribute,
    which is a list of `InnerBoundaryIs` instances.

    The `geometry` property returns a `geo.Polygon` object representing the
    geometry of the Polygon.

    Example usage::

        polygon = Polygon(outer_boundary=outer_boundary,
            inner_boundaries=[inner_boundary])
        print(polygon.geometry)


    https://developers.google.com/kml/documentation/kmlreference#polygon
    """

    extrude: bool | None
    tessellate: bool | None
    outer_boundary: OuterBoundaryIs | None
    inner_boundaries: list[InnerBoundaryIs]

    def __init__(
        self,
        *,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        id: str | None = None,
        target_id: str | None = None,
        extrude: bool | None = None,
        tessellate: bool | None = None,
        altitude_mode: AltitudeMode | None = None,
        outer_boundary: OuterBoundaryIs | None = None,
        inner_boundaries: Iterable[InnerBoundaryIs] | None = None,
        geometry: geo.Polygon | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a Geometry object.

        Parameters
        ----------
        ns : Optional[str]
            The namespace of the element.
        name_spaces : Optional[Dict[str, str]]
            The dictionary of namespace prefixes and URIs.
        id : Optional[str]
            The ID of the element.
        target_id : Optional[str]
            The target ID of the element.
        extrude : Optional[bool]
            The extrude flag of the element.
        tessellate : Optional[bool]
            The tessellate flag of the element.
        altitude_mode : Optional[AltitudeMode]
            The altitude mode of the element.
        outer_boundary : Optional[OuterBoundaryIs]
            The outer boundary of the element.
        inner_boundaries : Optional[Iterable[InnerBoundaryIs]]
            The inner boundaries of the element.
        geometry : Optional[geo.Polygon]
            The geometry object of the element.
        **kwargs : Any
            Additional keyword arguments.

        Raises
        ------
        GeometryError:
            If both outer_boundary and geometry are provided.

        Returns
        -------
        None

        """
        if outer_boundary is not None and geometry is not None:
            raise GeometryError(MsgMutualExclusive)
        if geometry is not None:
            outer_boundary = OuterBoundaryIs(geometry=geometry.exterior)
            inner_boundaries = [
                InnerBoundaryIs(geometry=interior) for interior in geometry.interiors
            ]
        self.outer_boundary = outer_boundary
        self.inner_boundaries = list(inner_boundaries) if inner_boundaries else []
        self.extrude = extrude
        self.tessellate = tessellate
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            id=id,
            target_id=target_id,
            altitude_mode=altitude_mode,
            **kwargs,
        )

    def __bool__(self) -> bool:
        """
        Return True if the outer boundary is defined, False otherwise.

        Returns
        -------
        bool
            True if the outer boundary is defined, False otherwise.

        """
        return bool(self.outer_boundary)

    @property
    def geometry(self) -> geo.Polygon | None:
        """
        Get the geometry object representing the geometry of the Polygon.

        Returns
        -------
        Optional[geo.Polygon]
            The geometry object representing the geometry of the Polygon.

        """
        if not self.outer_boundary:
            return None
        if not self.inner_boundaries:
            return geo.Polygon.from_linear_rings(
                cast("geo.LinearRing", self.outer_boundary.geometry),
            )
        return geo.Polygon.from_linear_rings(
            cast("geo.LinearRing", self.outer_boundary.geometry),
            *[
                interior.geometry
                for interior in self.inner_boundaries
                if interior.geometry is not None
            ],
        )

    def __repr__(self) -> str:
        """
        Create a string representation for Polygon.

        Returns
        -------
        str
            The string representation for Polygon.

        """
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"id={self.id!r}, "
            f"target_id={self.target_id!r}, "
            f"extrude={self.extrude!r}, "
            f"tessellate={self.tessellate!r}, "
            f"altitude_mode={self.altitude_mode}, "
            f"outer_boundary={self.outer_boundary!r}, "
            f"inner_boundaries={self.inner_boundaries!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    def __eq__(self, other: object) -> bool:
        """
        Check if the Polygon objects are equal.

        A Polygon whose outer boundary has coordinates which do not form a geometry
        is equal to nothing.
        """
        if isinstance(other, Polygon):
            if _is_unusable(self) or _is_unusable(other):
                return False
            return all(
                getattr(self, attr) == getattr(other, attr)
                for attr in (
                    "extrude",
                    "tessellate",
                    "geometry",
                    *xml_attrs,
                    *self._get_splat(),
                )
            )
        return super().__eq__(other)

    __hash__ = None  # type: ignore[assignment]


@_geometry_for_write.register
def _polygon_for_write(polygon: Polygon) -> Polygon | None:
    """Keep a polygon unless its outer ring has unusable coordinates."""
    return None if _is_unusable(polygon) else polygon


def _inner_boundaries_subelement(
    obj: _XMLObject,
    *,
    element: Element,
    attr_name: str,
    node_name: str,
    precision: int | None,
    verbosity: Verbosity | None,
    default: Any,
) -> None:
    """Add the inner boundaries, unless there is no outer boundary to cut into."""
    if getattr(obj, "outer_boundary", None):
        xml_subelement_list(
            obj,
            element=element,
            attr_name=attr_name,
            node_name=node_name,
            precision=precision,
            verbosity=cast("Verbosity", verbosity),
            default=default,
            prepare=_geometry_for_write,
        )


registry.register(
    Polygon,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(bool,),
        attr_name="extrude",
        node_name="extrude",
        get_kwarg=subelement_bool_kwarg,
        set_element=bool_subelement,
        default=False,
    ),
)
registry.register(
    Polygon,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(bool,),
        attr_name="tessellate",
        node_name="tessellate",
        get_kwarg=subelement_bool_kwarg,
        set_element=bool_subelement,
        default=False,
    ),
)
registry.register(
    Polygon,
    item=RegistryItem(
        ns_ids=("kml", "gx", ""),
        classes=(AltitudeMode,),
        attr_name="altitude_mode",
        node_name="altitudeMode",
        get_kwarg=subelement_enum_kwarg,
        set_element=enum_subelement,
        default=AltitudeMode.clamp_to_ground,
    ),
)
registry.register(
    Polygon,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(OuterBoundaryIs,),
        attr_name="outer_boundary",
        node_name="outerBoundaryIs",
        get_kwarg=xml_subelement_kwarg,
        set_element=geometry_subelement,
    ),
)
registry.register(
    Polygon,
    item=RegistryItem(
        ns_ids=("kml", ""),
        classes=(InnerBoundaryIs,),
        attr_name="inner_boundaries",
        node_name="innerBoundaryIs",
        get_kwarg=xml_subelement_list_kwarg,
        set_element=_inner_boundaries_subelement,
    ),
)


def _create_homogeneous_multigeometry(
    geom_type: str,
    geometries: Sequence[AnyGeometryType],
) -> MultiGeometryType | None:
    """
    Create a MultiGeometry from a sequence of geometries of a single type.

    Args:
    ----
        geom_type: The shared geom_type of the geometries.
        geometries: Sequence of geometries, all of the given geom_type.

    Returns:
    -------
        MultiGeometry if geom_type is recognized, else None.

    """
    if geom_type == geo.Point.__name__:
        points = [geom for geom in geometries if isinstance(geom, geo.Point)]
        return geo.MultiPoint.from_points(*points)
    if geom_type == geo.LineString.__name__:
        linestrings = [geom for geom in geometries if isinstance(geom, geo.LineString)]
        return geo.MultiLineString.from_linestrings(*linestrings)
    if geom_type == geo.Polygon.__name__:
        polygons = [geom for geom in geometries if isinstance(geom, geo.Polygon)]
        return geo.MultiPolygon.from_polygons(*polygons)
    return None


def create_multigeometry(
    geometries: Sequence[AnyGeometryType],
) -> MultiGeometryType | None:
    """
    Create a MultiGeometry from a sequence of geometries.

    Args:
    ----
        geometries: Sequence of geometries.

    Returns:
    -------
        MultiGeometry

    """
    geom_types = {geom.geom_type for geom in geometries}
    if not geom_types:
        return None
    if len(geom_types) == 1:
        multigeometry = _create_homogeneous_multigeometry(
            geom_types.pop(),
            geometries,
        )
        if multigeometry is not None:
            return multigeometry

    return geo.GeometryCollection(geometries)


class MultiGeometry(_BaseObject):
    """A container for zero or more geometry primitives."""

    kml_geometries: list["KMLGeometryType"]

    def __init__(
        self,
        *,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        id: str | None = None,
        target_id: str | None = None,
        extrude: bool | None = None,
        tessellate: bool | None = None,
        altitude_mode: AltitudeMode | None = None,
        kml_geometries: Iterable["KMLGeometryType"] | None = None,
        geometry: MultiGeometryType | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a Geometry object.

        Parameters
        ----------
        ns : str, optional
            The namespace for the KML element.
        name_spaces : dict, optional
            A dictionary of namespace prefixes and URIs.
        id : str, optional
            The ID of the KML element.
        target_id : str, optional
            The target ID of the KML element.
        kml_geometries : iterable of Point, LineString, Polygon, LinearRing,
            MultiGeometry
            A collection of KML geometries.
        geometry : MultiGeometryType, optional
            A multi-geometry object.
            Parameters for geometry and kml_geometries are mutually exclusive.
            When geometry is provided, kml_geometries will be created from it and
            you can specify additional parameters like extrude, tessellate, and
            altitude_mode which will be set on the individual geometries.
        extrude : bool, optional
            Specifies whether to extend the geometry to the ground.
            This is not set on the multi-geometry itself, but on the individual
            geometries.
        tessellate : bool, optional
            Specifies whether to allow the geometry to follow the terrain.
            This is not set on the multi-geometry itself, but on the individual
            geometries.
        altitude_mode : AltitudeMode, optional
            The altitude mode of the geometry. This is not set on the multi-geometry
            itself, but on the individual geometries.
        **kwargs : any
            Additional keyword arguments.

        Raises
        ------
        GeometryError
            If both `kml_geometries` and `geometry` are provided.

        Notes
        -----
        - If `geometry` is provided, it will be converted into a collection of KML
            geometries.

        """
        if kml_geometries is not None and geometry is not None:
            raise GeometryError(MsgMutualExclusive)
        if geometry is not None:
            kml_geometries = [
                create_kml_geometry(
                    geometry=geom,
                    ns=ns,
                    name_spaces=name_spaces,
                    extrude=extrude,
                    tessellate=tessellate,
                    altitude_mode=altitude_mode,
                )
                for geom in geometry.geoms
            ]
        self.kml_geometries = list(kml_geometries) if kml_geometries else []
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            id=id,
            target_id=target_id,
            **kwargs,
        )

    def __bool__(self) -> bool:
        """
        Check if the MultiGeometry has a geometry worth writing.

        A gx:Track without any coordinate has an empty geometry, but holds data.

        Returns
        -------
        bool
            True if any of the KML geometries is true, False otherwise.

        """
        return any(self.kml_geometries)

    def __repr__(self) -> str:
        """Return a string representation of the MultiGeometry."""
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"id={self.id!r}, "
            f"target_id={self.target_id!r}, "
            f"kml_geometries={self.kml_geometries!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    @property
    def geometry(self) -> MultiGeometryType | None:
        """Return the geometry of the MultiGeometry."""
        return create_multigeometry(
            [geom.geometry for geom in self.kml_geometries if geom.geometry],
        )


@_geometry_for_write.register
def _multigeometry_for_write(geometry: MultiGeometry) -> MultiGeometry:
    """Keep a collection even when it has no members."""
    return geometry


registry.register(
    MultiGeometry,
    item=RegistryItem(
        ns_ids=("kml", "", "gx"),
        classes=(
            Point,
            LineString,
            Polygon,
            LinearRing,
            MultiGeometry,
            Track,
            MultiTrack,
        ),
        attr_name="kml_geometries",
        node_name="Point,LineString,Polygon,LinearRing,MultiGeometry,Track,MultiTrack",
        get_kwarg=xml_subelement_list_kwarg,
        set_element=partial(xml_subelement_list, prepare=_geometry_for_write),
        custom_get_kwarg=xml_subelement_list_kwarg_ordered,
    ),
)


KMLGeometryType = (
    Point | LineString | Polygon | LinearRing | MultiGeometry | Track | MultiTrack
)


def _unknown_geometry_type(geometry: GeoType | GeoCollectionType) -> NoReturn:
    """
    Raise an error for an unknown geometry type.

    Args:
    ----
        geometry: The geometry object.

    Raises:
    ------
        KMLWriteError: If the geometry type is unknown.

    """
    msg = f"Unsupported geometry type {type(geometry)}"  # pragma: no cover
    raise KMLWriteError(msg)  # pragma: no cover


def create_kml_geometry(
    geometry: GeoType | GeoCollectionType,
    *,
    ns: str | None = None,
    name_spaces: dict[str, str] | None = None,
    id: str | None = None,
    target_id: str | None = None,
    extrude: bool | None = None,
    tessellate: bool | None = None,
    altitude_mode: AltitudeMode | None = None,
) -> KMLGeometryType:
    """
    Create a KML geometry from a geometry object.

    Args:
    ----
        geometry: Geometry object.
        ns: Namespace of the object
        name_spaces: Name spaces of the object
        id: Id of the object
        target_id: Target id of the object
        extrude: Specifies whether to connect the feature to the ground with a line.
        tessellate: Specifies whether to allow the LineString to follow the terrain.
        altitude_mode: Specifies how altitude components in the <coordinates>
        element are interpreted.

    Returns:
    -------
        KML geometry object.

    """
    _map_to_kml: dict[
        type[GeoType | GeoCollectionType],
        type[KMLGeometryType],
    ] = {
        geo.Point: Point,
        geo.Polygon: Polygon,
        geo.LinearRing: LinearRing,
        geo.LineString: LineString,
        geo.MultiPoint: MultiGeometry,
        geo.MultiLineString: MultiGeometry,
        geo.MultiPolygon: MultiGeometry,
        geo.GeometryCollection: MultiGeometry,
    }
    geom = shape(geometry)
    for geometry_class, kml_class in _map_to_kml.items():
        if isinstance(geom, geometry_class):
            return kml_class(
                ns=ns,
                name_spaces=name_spaces,
                id=id,
                target_id=target_id,
                extrude=extrude,
                tessellate=tessellate,
                altitude_mode=altitude_mode,
                geometry=geom,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
            )

    _unknown_geometry_type(geometry)  # pragma: no cover
