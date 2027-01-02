# Copyright (C) 2012 - 2023  Christian Ledermann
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
Date and time handling in KML.

Any Feature in KML can have time data associated with it.
This time data has the effect of restricting the visibility of the data set to a given
time period or point in time.

https://developers.google.com/kml/documentation/time
"""

import re
from contextlib import suppress
from datetime import UTC
from datetime import date
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from typing import Any
from typing import Self

import arrow

from fastkml import config
from fastkml.enums import DateTimeResolution
from fastkml.helpers import datetime_subelement
from fastkml.helpers import datetime_subelement_kwarg
from fastkml.kml_base import _BaseObject
from fastkml.registry import RegistryItem
from fastkml.registry import registry

__all__ = [
    "KmlDateTime",
    "TimeSpan",
    "TimeStamp",
]

# regular expression to parse a gYearMonth string
# year and month may be separated by an optional dash
# year is always 4 digits, month, day is always 2 digits
year_month_day = re.compile(
    r"^(?P<year>\d{4})(?:-)?(?:(?P<month>\d{2})(?:-)?(?P<day>\d{2})?)?$",
)


def adjust_date_to_resolution(
    dt: date | datetime,
    resolution: DateTimeResolution | None = None,
) -> date | datetime:
    """
    Adjust the date or datetime to the specified resolution.

    This function adjusts the date or datetime to the specified resolution.
    If the resolution is not specified, the function will return the date or
    datetime as is.

    The function will return the date if the resolution is set to year,
    year_month, or date. If the resolution is set to datetime, the function
    will return the datetime as is.

    Args:
    ----
        dt : Union[date, datetime]
            The date or datetime to adjust.
        resolution : Optional[DateTimeResolution], optional
            The resolution to adjust the date or datetime to, by default None.

    Returns:
    -------
        Union[date, datetime]
            The adjusted date or datetime.

    """
    if resolution == DateTimeResolution.year:
        return date(dt.year, 1, 1)
    if resolution == DateTimeResolution.year_month:
        return date(dt.year, dt.month, 1)
    return (
        dt.date()
        if isinstance(dt, datetime) and resolution == DateTimeResolution.date
        else dt
    )


def _with_schema_offset(value: datetime) -> datetime:
    """
    Convert to an offset which KML can express, if it cannot express the offset.

    The offset of an XML Schema dateTime has no seconds and is at most 14 hours,
    unlike local mean time. The value is converted to UTC or, if that leaves the
    `datetime` range, to an offset of 14 hours. A time which is out of range with
    either is returned unchanged.
    """
    offset = value.utcoffset()
    if offset is None:
        return value
    limit = timedelta(hours=14)
    if not offset % timedelta(minutes=1) and abs(offset) <= limit:
        return value
    with suppress(OverflowError):
        return value.astimezone(UTC)
    # near year 1 or 9999 the offset of the same sign keeps the time in range
    target = limit if offset > timedelta(0) else -limit
    with suppress(OverflowError):
        wall_time = value.replace(tzinfo=None) + (target - offset)
        return wall_time.replace(tzinfo=timezone(target))
    return value


class KmlDateTime:
    """
    A KML DateTime object.

    This class is used to parse and format KML DateTime objects.

    A KML DateTime object is a string that conforms to the ISO 8601 standard
    for date and time representation. The following formats are supported:

    - yyyy-mm-ddThh:mm:sszzzzzz
    - yyyy-mm-ddThh:mm:ss
    - yyyy-mm-dd
    - yyyy-mm
    - yyyy

    The T is the separator between the date and the time, and the time zone
    is either Z (for UTC) or zzzzzz, which represents ±hh:mm in relation to
    UTC. Additionally, the value can be expressed as a date only.

    The precision of the DateTime is dictated by the DateTime value
    which can be one of the following:

    - dateTime gives second resolution
    - date gives day resolution
    - gYearMonth gives month resolution
    - gYear gives year resolution

    The KmlDateTime class can be used to parse a KML DateTime string into a
    Python datetime object, or to format a Python datetime object into a
    KML DateTime string.

    The KmlDateTime class is used by the TimeStamp and TimeSpan classes.
    """

    def __init__(
        self,
        dt: date | datetime,
        resolution: DateTimeResolution | str | None = None,
    ) -> None:
        """
        Initialize a KmlDateTime object.

        Args:
        ----
            dt : Union[date, datetime]
                The date or datetime to adjust.
            resolution : DateTimeResolution or str, optional
                The resolution or its KML value, such as ``"date"``.
                If omitted, the resolution is inferred from ``dt``.

        """
        if resolution is None:
            # sourcery skip: swap-if-expression
            resolution = (
                DateTimeResolution.date
                if not isinstance(dt, datetime)
                else DateTimeResolution.datetime
            )
        else:
            resolution = DateTimeResolution(resolution)
        self.dt = adjust_date_to_resolution(dt, resolution)
        self.resolution = (
            DateTimeResolution.date
            if not isinstance(self.dt, datetime)
            and resolution == DateTimeResolution.datetime
            else resolution
        )

    def __repr__(self) -> str:
        """Create a string (c)representation for KmlDateTime."""
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"dt={self.dt!r}, "
            f"resolution={self.resolution!r}, "
            ")"
        )

    def __bool__(self) -> bool:
        """Return True if the date or datetime is valid."""
        return isinstance(self.dt, date)

    def __eq__(self, other: object) -> bool:
        """Return True if the two objects are equal."""
        if not isinstance(other, KmlDateTime) or self.resolution != other.resolution:
            return False
        if isinstance(self.dt, datetime) and isinstance(other.dt, datetime):
            offset = self.dt.utcoffset()
            other_offset = other.dt.utcoffset()
            if offset is not None and other_offset is not None:
                # Converting to UTC overflows at the ends of the datetime range.
                local_difference = self.dt.replace(tzinfo=None) - other.dt.replace(
                    tzinfo=None,
                )
                return local_difference == offset - other_offset
        return self.dt == other.dt

    __hash__ = None  # type: ignore[assignment]

    def __str__(self) -> str:
        """Return the KML DateTime string representation of the object."""
        if self.resolution == DateTimeResolution.year:
            return f"{self.dt.year:04d}"
        if self.resolution == DateTimeResolution.year_month:
            return f"{self.dt.year:04d}-{self.dt.month:02d}"
        if self.resolution == DateTimeResolution.date:
            return (
                self.dt.date().isoformat()
                if isinstance(self.dt, datetime)
                else self.dt.isoformat()
            )
        if isinstance(self.dt, datetime):
            return _with_schema_offset(self.dt).isoformat()
        return self.dt.isoformat()

    @classmethod
    def parse(cls, datestr: str) -> Self:
        """
        Parse a KML DateTime string into a KmlDateTime object.

        Raises
        ------
        ValueError
            If the string is not a valid KML DateTime or the resulting moment
            lies outside the range of `datetime` (years 1 to 9999).

        """
        resolution = None
        dt = None
        if year_month_day_match := year_month_day.match(datestr):
            year = int(year_month_day_match.group("year"))
            month = int(year_month_day_match.group("month") or 1)
            day = int(year_month_day_match.group("day") or 1)
            dt = date(year, month, day)
            resolution = DateTimeResolution.date
            if year_month_day_match.group("day") is None:
                resolution = DateTimeResolution.year_month
            if year_month_day_match.group("month") is None:
                resolution = DateTimeResolution.year
            return cls(dt, resolution)
        try:
            dt = arrow.get(datestr).datetime
        except OverflowError as exc:
            msg = f"Date {datestr!r} is out of range"
            raise ValueError(msg) from exc
        return cls(dt, DateTimeResolution.datetime)

    @classmethod
    def get_ns_id(cls) -> str:
        """Return the namespace ID."""
        return config.KML


class _TimePrimitive(_BaseObject):
    """
    Abstract element that cannot be used directly in a KML file.

    This element is extended by the <TimeSpan> and <TimeStamp> elements.
    https://developers.google.com/kml/documentation/kmlreference#timeprimitive
    """


class TimeStamp(_TimePrimitive):
    """
    Represents a single moment in time.

    https://developers.google.com/kml/documentation/kmlreference#timestamp
    """

    def __init__(
        self,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        *,
        id: str | None = None,
        target_id: str | None = None,
        timestamp: KmlDateTime | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a new instance of the Times class.

        Args:
        ----
            ns : str, optional
                The namespace for the element, by default None.
            name_spaces : dict[str, str], optional
                The dictionary of namespace prefixes and URIs, by default None.
            id : str, optional
                The ID of the element, by default None.
            target_id : str, optional
                The target ID of the element, by default None.
            timestamp : KmlDateTime, optional
                The timestamp of the element, by default None.
            **kwargs : Any
                Additional keyword arguments.

        Returns:
        -------
            None

        """
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            id=id,
            target_id=target_id,
            **kwargs,
        )
        self.timestamp = timestamp

    def __repr__(self) -> str:
        """Create a string (c)representation for TimeStamp."""
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"id={self.id!r}, "
            f"target_id={self.target_id!r}, "
            f"timestamp={self.timestamp!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    def __bool__(self) -> bool:
        """Return True if the timestamp is valid."""
        return bool(self.timestamp)


registry.register(
    TimeStamp,
    item=RegistryItem(
        ns_ids=("kml", "gx", ""),
        classes=(KmlDateTime,),
        attr_name="timestamp",
        node_name="when",
        get_kwarg=datetime_subelement_kwarg,
        set_element=datetime_subelement,
    ),
)


class TimeSpan(_TimePrimitive):
    """
    Represents an extent in time bounded by begin and end dateTimes.

    https://developers.google.com/kml/documentation/kmlreference#timespan
    """

    def __init__(
        self,
        ns: str | None = None,
        name_spaces: dict[str, str] | None = None,
        *,
        id: str | None = None,
        target_id: str | None = None,
        begin: KmlDateTime | None = None,
        end: KmlDateTime | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize a new instance of the Times class.

        Args:
        ----
            ns (Optional[str]): The namespace for the element.
            name_spaces (Optional[Dict[str, str]]): The dictionary of namespace prefixes
                and URIs.
            id (Optional[str]): The ID of the element.
            target_id (Optional[str]): The target ID of the element.
            begin (Optional[KmlDateTime]): The begin time.
            end (Optional[KmlDateTime]): The end time.
            **kwargs (Any): Additional keyword arguments.

        Returns:
        -------
            None

        """
        super().__init__(
            ns=ns,
            name_spaces=name_spaces,
            id=id,
            target_id=target_id,
            **kwargs,
        )
        self.begin = begin
        self.end = end

    def __repr__(self) -> str:
        """Create a string (c)representation for TimeSpan."""
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}("
            f"ns={self.ns!r}, "
            f"name_spaces={self.name_spaces!r}, "
            f"id={self.id!r}, "
            f"target_id={self.target_id!r}, "
            f"begin={self.begin!r}, "
            f"end={self.end!r}, "
            f"**{self._get_splat()!r},"
            ")"
        )

    def __bool__(self) -> bool:
        """Return True if the begin or end date is valid."""
        return bool(self.begin) or bool(self.end)


registry.register(
    TimeSpan,
    item=RegistryItem(
        ns_ids=("kml", "gx", ""),
        classes=(KmlDateTime,),
        attr_name="begin",
        node_name="begin",
        get_kwarg=datetime_subelement_kwarg,
        set_element=datetime_subelement,
    ),
)
registry.register(
    TimeSpan,
    item=RegistryItem(
        ns_ids=("kml", "gx", ""),
        classes=(KmlDateTime,),
        attr_name="end",
        node_name="end",
        get_kwarg=datetime_subelement_kwarg,
        set_element=datetime_subelement,
    ),
)
