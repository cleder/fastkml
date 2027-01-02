# Copyright (C) 2022 - 2024 Christian Ledermann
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

"""Test the times classes."""

import datetime as dt
import time

import pytest
from dateutil.tz import gettz
from dateutil.tz import tzoffset
from dateutil.tz import tzutc

import fastkml as kml
from fastkml.enums import DateTimeResolution
from fastkml.exceptions import KMLParseError
from fastkml.times import KmlDateTime
from fastkml.times import adjust_date_to_resolution
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestDateTime(StdLibrary):
    """KmlDateTime implementation is independent of XML parser."""

    def test_adjust_without_resolution_preserves_time(self) -> None:
        zone = dt.timezone(dt.timedelta(hours=5, minutes=30))
        moment = dt.datetime(2025, 6, 7, 12, 34, 56, 789000, tzinfo=zone)

        assert adjust_date_to_resolution(moment) is moment
        assert (
            adjust_date_to_resolution(moment, DateTimeResolution.date) == moment.date()
        )

    def test_kml_datetime_year(self) -> None:
        moment = dt.datetime(2000, 1, 1)  # noqa: DTZ001

        kdt = KmlDateTime(moment, DateTimeResolution.year)

        assert kdt.resolution == DateTimeResolution.year
        assert str(kdt) == "2000"
        assert bool(kdt)

    def test_kml_datetime_year_month(self) -> None:
        moment = dt.datetime(2000, 3, 1)  # noqa: DTZ001

        kdt = KmlDateTime(moment, DateTimeResolution.year_month)

        assert kdt.resolution == DateTimeResolution.year_month
        assert str(kdt) == "2000-03"
        assert bool(kdt)

    def test_kml_datetime_date(self) -> None:
        moment = dt.datetime.now()  # noqa: DTZ005

        kdt = KmlDateTime(moment, DateTimeResolution.date)

        assert kdt.resolution == DateTimeResolution.date
        assert str(kdt) == moment.date().isoformat()
        assert bool(kdt)

    @staticmethod
    def test_kml_datetime_string_resolution() -> None:
        moment = dt.datetime(2025, 6, 7, 12, 34, tzinfo=dt.UTC)

        kdt = KmlDateTime(moment, resolution="date")

        assert kdt.resolution is DateTimeResolution.date
        assert kdt.dt == moment.date()
        assert str(kdt) == "2025-06-07"

    @staticmethod
    def test_kml_datetime_unknown_resolution() -> None:
        with pytest.raises(ValueError, match="DateTimeResolution"):
            KmlDateTime(dt.date(2025, 6, 7), resolution="hour")

    @staticmethod
    def test_kml_datetime_non_string_resolution() -> None:
        with pytest.raises(ValueError, match="Unknown value 5 for DateTimeResolution"):
            KmlDateTime(
                dt.date(2025, 6, 7),
                resolution=5,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
            )

    def test_kml_datetime_date_implicit(self) -> None:
        moment = dt.date.today()  # noqa: DTZ011

        kdt = KmlDateTime(moment)

        assert kdt.resolution == DateTimeResolution.date
        assert str(kdt) == moment.isoformat()
        assert bool(kdt)

    def test_kml_datetime_datetime(self) -> None:
        moment = dt.datetime.now()  # noqa: DTZ005

        kdt = KmlDateTime(moment, DateTimeResolution.datetime)

        assert kdt.resolution == DateTimeResolution.datetime
        assert str(kdt) == moment.isoformat()
        assert bool(kdt)

    def test_kml_datetime_datetime_implicit(self) -> None:
        moment = dt.datetime.now()  # noqa: DTZ005

        kdt = KmlDateTime(moment)

        assert kdt.resolution == DateTimeResolution.datetime
        assert str(kdt) == moment.isoformat()
        assert bool(kdt)

    def test_kml_datetime_no_datetime(self) -> None:
        """When we pass moment as None bool() should return False."""
        kdt = KmlDateTime(None)  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]

        assert kdt.resolution == DateTimeResolution.date
        assert not bool(kdt)
        with pytest.raises(
            AttributeError,
            match=r"^'NoneType' object has no attribute 'isoformat'$",
        ):
            str(kdt)

    def test_kml_datetime_in_dst_fall_back(self) -> None:
        moment = dt.datetime(2016, 10, 30, 3, 30, tzinfo=gettz("Europe/Helsinki"))

        kdt_dst_0 = KmlDateTime(moment)
        kdt_dst_1 = KmlDateTime(moment.replace(fold=1))
        kdt_no_dst = KmlDateTime(moment.replace(tzinfo=gettz("Etc/GMT-3")))

        assert kdt_dst_0 != kdt_dst_1
        assert kdt_dst_0 == kdt_no_dst
        assert str(kdt_dst_0) != str(kdt_dst_1)
        assert str(kdt_dst_0) == str(kdt_no_dst)

    def test_parse_year(self) -> None:
        moment = KmlDateTime.parse("2000")

        assert moment
        assert moment.resolution == DateTimeResolution.year
        assert moment.dt == dt.date(2000, 1, 1)

    def test_parse_year_0(self) -> None:
        with pytest.raises(
            ValueError,
            match=r"^year 0 is out of range$|year must be in 1..9999",
        ):
            KmlDateTime.parse("0000")

    def test_parse_year_month(self) -> None:
        moment = KmlDateTime.parse("2000-03")

        assert moment
        assert moment.resolution == DateTimeResolution.year_month
        assert moment.dt == dt.date(2000, 3, 1)

    def test_parse_year_month_no_dash(self) -> None:
        moment = KmlDateTime.parse("200004")

        assert moment
        assert moment.resolution == DateTimeResolution.year_month
        assert moment.dt == dt.date(2000, 4, 1)

    def test_parse_year_month_0(self) -> None:
        with pytest.raises(ValueError, match=r"month must be in 1..12"):
            KmlDateTime.parse("2000-00")

    def test_parse_year_month_13(self) -> None:
        with pytest.raises(ValueError, match=r"month must be in 1..12"):
            KmlDateTime.parse("2000-13")

    def test_parse_year_month_day(self) -> None:
        moment = KmlDateTime.parse("2000-03-01")

        assert moment
        assert moment.resolution == DateTimeResolution.date
        assert moment.dt == dt.date(2000, 3, 1)

    def test_parse_year_month_day_no_dash(self) -> None:
        moment = KmlDateTime.parse("20000401")

        assert moment
        assert moment.resolution == DateTimeResolution.date
        assert moment.dt == dt.date(2000, 4, 1)

    def test_parse_year_month_day_0(self) -> None:
        with pytest.raises(
            ValueError,
            match="day ",
        ):
            KmlDateTime.parse("2000-05-00")

    def test_parse_datetime_utc(self) -> None:
        moment = KmlDateTime.parse("1997-07-16T07:30:15Z")

        assert moment
        assert moment.resolution == DateTimeResolution.datetime
        assert moment.dt == dt.datetime(1997, 7, 16, 7, 30, 15, tzinfo=tzutc())

    def test_parse_datetime_with_tz(self) -> None:
        moment = KmlDateTime.parse("1997-07-16T07:30:15+01:00")

        assert moment
        assert moment.resolution == DateTimeResolution.datetime
        assert moment.dt == dt.datetime(
            1997,
            7,
            16,
            7,
            30,
            15,
            tzinfo=tzoffset(None, 3600),
        )

    def test_parse_datetime_with_tz_no_colon(self) -> None:
        moment = KmlDateTime.parse("1997-07-16T07:30:15+0100")

        assert moment
        assert moment.resolution == DateTimeResolution.datetime
        assert moment.dt == dt.datetime(
            1997,
            7,
            16,
            7,
            30,
            15,
            tzinfo=tzoffset(None, 3600),
        )

    def test_parse_datetime_no_tz(self) -> None:
        moment = KmlDateTime.parse("1997-07-16T07:30:15")

        assert moment
        assert moment.resolution == DateTimeResolution.datetime
        assert moment.dt == dt.datetime(1997, 7, 16, 7, 30, 15, tzinfo=tzutc())

    def test_parse_datetime_empty(self) -> None:
        with pytest.raises(
            ValueError,
            match=r"^Could not match input '' to any of the following formats:",
        ):
            KmlDateTime.parse("")

    @pytest.mark.parametrize(
        "datestr",
        [
            "9999-12-31T24:00:00",
            "9999-12-31T24:00:00Z",
            "9999-12-31T24:00:00+01:00",
        ],
    )
    def test_parse_datetime_midnight_at_end_of_max_day(self, datestr: str) -> None:
        """Hour 24 on the last day must raise ValueError, not OverflowError."""
        with pytest.raises(ValueError, match=r"out of range"):
            KmlDateTime.parse(datestr)

    def test_parse_datetime_midnight_rolls_over(self) -> None:
        """Hour 24 on any earlier day still means midnight of the next day."""
        moment = KmlDateTime.parse("2020-12-31T24:00:00")

        assert moment
        assert moment.resolution == DateTimeResolution.datetime
        assert moment.dt == dt.datetime(2021, 1, 1, tzinfo=tzutc())

    @pytest.mark.parametrize("datestr", ["2020--31", "2020--12", "2020--99"])
    def test_parse_day_without_month(self, datestr: str) -> None:
        pattern = rf"^Could not match input '{datestr}' to any of the following"
        with pytest.raises(ValueError, match=pattern):
            KmlDateTime.parse(datestr)

    @pytest.mark.parametrize(
        ("datestr", "expected"),
        [
            ("2020-", dt.date(2020, 1, 1)),
            ("2020-05-", dt.date(2020, 5, 1)),
            ("202005-", dt.date(2020, 5, 1)),
        ],
    )
    def test_parse_trailing_dash_is_lenient(
        self,
        datestr: str,
        expected: dt.date,
    ) -> None:
        assert KmlDateTime.parse(datestr).dt == expected

    def test_parse_year_month_5(self) -> None:
        """Test that a single digit month is invalid."""
        with pytest.raises(
            ValueError,
            match=r"^Could not match input '19973' to any of the following formats:",
        ):
            KmlDateTime.parse("19973")

    def test_kml_datetime_date_resolution_drops_time(self) -> None:
        """A user's day-precision time must equal that day read back from KML."""
        moment = dt.datetime(2000, 3, 1, 12, 30)  # noqa: DTZ001

        kdt = KmlDateTime(moment, DateTimeResolution.date)

        assert kdt == KmlDateTime.parse("2000-03-01")

    def test_kml_datetime_different_resolution_not_equal(self) -> None:
        """Users comparing features must not see a year and a day as the same time."""
        moment = dt.date(2000, 1, 1)

        year = KmlDateTime(moment, DateTimeResolution.year)
        day = KmlDateTime(moment, DateTimeResolution.date)

        assert year != day

    @pytest.mark.skipif(not hasattr(time, "tzset"), reason="needs time.tzset")
    def test_kml_datetime_equal_at_max_date_ahead_of_utc(self) -> None:
        """Far-future KML times must compare on any host timezone without overflow."""
        moment = dt.datetime(9999, 12, 31, 23, 0, tzinfo=tzutc())

        try:
            with pytest.MonkeyPatch.context() as mp:
                mp.setenv("TZ", "UTC-12")
                time.tzset()

                assert KmlDateTime(moment) == KmlDateTime(moment)
        finally:
            time.tzset()

    def test_kml_datetime_date_with_datetime_resolution(self) -> None:
        """
        A date has no time of day, so it must get day precision.

        Otherwise it differs from that day read from KML (KmlDateTime docstring
        in fastkml/times.py).
        """
        moment = dt.date(2000, 1, 1)

        kdt = KmlDateTime(moment, DateTimeResolution.datetime)

        assert kdt.resolution == DateTimeResolution.date

    def test_kml_datetime_repr_round_trips(self) -> None:
        """A developer can rebuild an equal KML time from its printed repr."""
        kdt = KmlDateTime(dt.date(2000, 3, 1), DateTimeResolution.year_month)

        restored = eval(  # noqa: S307
            repr(kdt),
            {},
            {
                "fastkml": kml,
                "datetime": dt,
                "DateTimeResolution": DateTimeResolution,
            },
        )

        assert restored == kdt

    def test_str_follows_a_changed_resolution(self) -> None:
        """Narrowing the resolution of a date and time writes only the date."""
        moment = KmlDateTime(dt.datetime(2020, 5, 17, 13, 45, tzinfo=dt.UTC))
        moment.resolution = DateTimeResolution.date

        assert str(moment) == "2020-05-17"

    def test_str_of_a_date_with_datetime_resolution(self) -> None:
        """A date has no time to write, whatever resolution is asked for."""
        moment = KmlDateTime(dt.date(2020, 5, 17))
        moment.resolution = DateTimeResolution.datetime

        assert str(moment) == "2020-05-17"


class _NoOffset(dt.tzinfo):
    def utcoffset(self, _: dt.datetime | None) -> None:
        return None

    tzname = dst = utcoffset


class TestDateTimeEquality(StdLibrary):
    """Test comparing KmlDateTime objects."""

    @pytest.mark.parametrize(
        "value",
        ["0001-01-01T00:00:00+01:00", "9999-12-31T23:59:59-01:00"],
    )
    def test_equal_outside_utc_range(self, value: str) -> None:
        assert KmlDateTime.parse(value) == KmlDateTime.parse(value)

    def test_not_equal_outside_utc_range(self) -> None:
        assert KmlDateTime.parse("9999-12-31T23:59:59-01:00") != KmlDateTime.parse(
            "9999-12-31T23:59:59-02:00",
        )

    def test_equal_in_repeated_hour_across_timezones(self) -> None:
        local = dt.datetime(2024, 10, 27, 2, 30, tzinfo=gettz("Europe/Berlin"))
        utc = local.astimezone(dt.UTC)

        assert KmlDateTime(local) == KmlDateTime(utc)

    def test_equal_without_utc_offset(self) -> None:
        value = dt.datetime(2024, 1, 1, 12, tzinfo=_NoOffset())

        assert KmlDateTime(value) == KmlDateTime(value)


class TestDateTimeSchemaOffset(StdLibrary):
    """An XML Schema offset has no seconds and is at most 14 hours."""

    @pytest.mark.parametrize(
        ("offset", "expected"),
        [
            (dt.timedelta(minutes=53, seconds=28), "1849-12-31T23:06:32+00:00"),
            (dt.timedelta(hours=14, minutes=1), "1849-12-31T09:59:00+00:00"),
            (-dt.timedelta(hours=15, minutes=56), "1850-01-01T15:56:00+00:00"),
            (dt.timedelta(hours=14), "1850-01-01T00:00:00+14:00"),
            (-dt.timedelta(hours=14), "1850-01-01T00:00:00-14:00"),
        ],
    )
    def test_written_with_schema_offset(
        self,
        offset: dt.timedelta,
        expected: str,
    ) -> None:
        value = dt.datetime(1850, 1, 1, tzinfo=dt.timezone(offset))

        moment = KmlDateTime(value)

        assert str(moment) == expected
        assert KmlDateTime.parse(str(moment)) == moment

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (
                dt.datetime(
                    1,
                    1,
                    1,
                    tzinfo=dt.timezone(dt.timedelta(minutes=53, seconds=28)),
                ),
                "0001-01-01T13:06:32+14:00",
            ),
            (
                dt.datetime(
                    9999,
                    12,
                    31,
                    23,
                    59,
                    tzinfo=dt.timezone(-dt.timedelta(minutes=53, seconds=28)),
                ),
                "9999-12-31T10:52:28-14:00",
            ),
        ],
    )
    def test_written_with_14_hours_if_utc_is_out_of_range(
        self,
        value: dt.datetime,
        expected: str,
    ) -> None:
        moment = KmlDateTime(value)

        assert str(moment) == expected
        assert KmlDateTime.parse(str(moment)) == moment

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (
                dt.datetime(1, 1, 1, tzinfo=dt.timezone(dt.timedelta(hours=15))),
                "0001-01-01T00:00:00+15:00",
            ),
            (
                dt.datetime(
                    9999,
                    12,
                    31,
                    23,
                    59,
                    tzinfo=dt.timezone(-dt.timedelta(hours=15)),
                ),
                "9999-12-31T23:59:00-15:00",
            ),
        ],
    )
    def test_unchanged_if_14_hours_is_out_of_range(
        self,
        value: dt.datetime,
        expected: str,
    ) -> None:
        assert str(KmlDateTime(value)) == expected


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    @pytest.mark.parametrize("value", ["0001", "0999-03"])
    def test_timestamp_keeps_four_digit_year(self, value: str) -> None:
        moment = KmlDateTime.parse(value)
        stamp = kml.TimeStamp(timestamp=moment)

        assert str(moment) == value
        assert kml.TimeStamp.from_string(stamp.to_string()).timestamp == moment

    def test_timestamp(self) -> None:
        now = dt.datetime.now()  # noqa: DTZ005
        moment = KmlDateTime(now)

        ts = kml.TimeStamp(timestamp=moment)

        assert ts.timestamp
        assert ts.timestamp.dt == now
        assert ts.timestamp.resolution == DateTimeResolution.datetime
        assert "TimeStamp>" in str(ts.to_string())
        assert "when>" in str(ts.to_string())
        assert now.isoformat() in str(ts.to_string())
        y2k = KmlDateTime(dt.date(2000, 1, 1))
        ts = kml.TimeStamp(timestamp=y2k)
        assert ts.timestamp == y2k
        assert "2000-01-01" in str(ts.to_string())

    def test_timespan(self) -> None:
        now = KmlDateTime(dt.datetime.now())  # noqa: DTZ005
        y2k = KmlDateTime(dt.datetime(2000, 1, 1))  # noqa: DTZ001

        ts = kml.TimeSpan(end=now, begin=y2k)

        assert ts.end == now
        assert ts.begin == y2k
        assert "TimeSpan>" in str(ts.to_string())
        assert "begin>" in str(ts.to_string())
        assert "end>" in str(ts.to_string())
        assert now.dt.isoformat() in str(ts.to_string())
        assert y2k.dt.isoformat() in str(ts.to_string())
        ts.end = None
        assert now.dt.isoformat() not in str(ts.to_string())
        assert y2k.dt.isoformat() in str(ts.to_string())
        assert ts
        ts.begin = None
        assert not ts

    def test_feature_timestamp(self) -> None:
        now = dt.datetime.now()  # noqa: DTZ005
        f = kml.Document()

        f.times = kml.TimeStamp(timestamp=KmlDateTime(now))

        assert f.time_stamp
        assert f.time_stamp.dt == now
        assert now.isoformat() in str(f.to_string())
        assert "TimeStamp>" in str(f.to_string())
        assert "when>" in str(f.to_string())
        f.times = kml.TimeStamp(timestamp=KmlDateTime(now.date()))
        assert now.date().isoformat() in str(f.to_string())
        assert now.isoformat() not in str(f.to_string())
        f.times = None
        assert "TimeStamp>" not in str(f.to_string())

    def test_feature_timespan(self) -> None:
        now = dt.datetime.now()  # noqa: DTZ005
        y2k = dt.datetime(2000, 1, 1)  # noqa: DTZ001
        f = kml.Document()
        f.times = kml.TimeSpan(begin=KmlDateTime(y2k), end=KmlDateTime(now))
        assert f.begin == KmlDateTime(y2k)
        assert f.end == KmlDateTime(now)
        assert now.isoformat() in str(f.to_string())
        assert "2000-01-01" in str(f.to_string())
        assert "TimeSpan>" in str(f.to_string())
        assert "begin>" in str(f.to_string())
        assert "end>" in str(f.to_string())
        f.times = kml.TimeSpan(begin=KmlDateTime(y2k))
        assert now.isoformat() not in str(f.to_string())
        assert "2000-01-01" in str(f.to_string())
        assert "TimeSpan>" in str(f.to_string())
        assert "begin>" in str(f.to_string())
        assert "end>" not in str(f.to_string())
        f.times = None
        assert "TimeSpan>" not in str(f.to_string())

    def test_read_timestamp_year(self) -> None:
        doc = """
        <TimeStamp>
          <when>1997</when>
        </TimeStamp>
        """

        ts = kml.TimeStamp.from_string(doc, ns="")

        assert ts.timestamp
        assert ts.timestamp.resolution == DateTimeResolution.year
        assert ts.timestamp.dt == dt.date(1997, 1, 1)

    def test_read_timestamp_year_month(self) -> None:
        doc = """
        <TimeStamp>
          <when>1997-07</when>
        </TimeStamp>
        """

        ts = kml.TimeStamp.from_string(doc, ns="")

        assert ts.timestamp
        assert ts.timestamp.resolution == DateTimeResolution.year_month
        assert ts.timestamp.dt == dt.date(1997, 7, 1)

    def test_read_timestamp_ym_no_hyphen(self) -> None:
        doc = """
        <TimeStamp>
          <when>199808</when>
        </TimeStamp>
        """

        ts = kml.TimeStamp.from_string(doc, ns="")

        assert ts.timestamp
        assert ts.timestamp.resolution == DateTimeResolution.year_month
        assert ts.timestamp.dt == dt.date(1998, 8, 1)

    def test_read_timestamp_ymd(self) -> None:
        doc = """
        <TimeStamp>
          <when>1997-07-16</when>
        </TimeStamp>
        """

        ts = kml.TimeStamp.from_string(doc, ns="")

        assert ts.timestamp
        assert ts.timestamp.resolution == DateTimeResolution.date
        assert ts.timestamp.dt == dt.date(1997, 7, 16)

    def test_read_timestamp_invalid(self) -> None:
        doc = """
        <TimeStamp>
          <when>jan1997</when>
        </TimeStamp>
        """

        ts = kml.TimeStamp.from_string(doc, ns="", strict=False)

        assert ts.timestamp is None

    def test_read_timestamp_out_of_range_is_lenient(self) -> None:
        doc = """
        <TimeStamp>
          <when>9999-12-31T24:00:00</when>
        </TimeStamp>
        """

        ts = kml.TimeStamp.from_string(doc, ns="", strict=False)

        assert ts.timestamp is None

    def test_read_timestamp_out_of_range_is_strict(self) -> None:
        doc = """
        <TimeStamp>
          <when>9999-12-31T24:00:00</when>
        </TimeStamp>
        """

        with pytest.raises(KMLParseError, match="expected: DateTime"):
            kml.TimeStamp.from_string(doc, ns="")

    def test_read_timestamp_empty(self) -> None:
        doc = """
        <TimeStamp>
          <when></when>
        </TimeStamp>
        """

        ts = kml.TimeStamp.from_string(doc, ns="")

        assert ts.timestamp is None

    def test_read_timestamp_utc(self) -> None:
        # dateTime (YYYY-MM-DDThh:mm:ssZ)
        # Here, T is the separator between the calendar and the hourly notation
        # of time, and Z indicates UTC. (Seconds are required.)
        doc = """
        <TimeStamp>
          <when>1997-07-16T07:30:15Z</when>
        </TimeStamp>
        """

        ts = kml.TimeStamp.from_string(doc, ns="")

        assert ts.timestamp
        assert ts.timestamp.resolution == DateTimeResolution.datetime
        assert ts.timestamp.dt == dt.datetime(
            1997,
            7,
            16,
            7,
            30,
            15,
            tzinfo=tzutc(),
        )

    def test_read_timestamp_utc_offset(self) -> None:
        doc = """
        <TimeStamp>
          <when>1997-07-16T10:30:15+03:00</when>
        </TimeStamp>
        """

        ts = kml.TimeStamp.from_string(doc, ns="")

        assert ts.timestamp
        assert ts.timestamp.resolution == DateTimeResolution.datetime
        assert ts.timestamp.dt == dt.datetime(
            1997,
            7,
            16,
            10,
            30,
            15,
            tzinfo=tzoffset(None, 10800),
        )

    def test_read_timespan(self) -> None:
        doc = """
        <TimeSpan>
            <begin>1876-08-01</begin>
            <end>1997-07-16T07:30:15Z</end>
        </TimeSpan>
        """

        ts = kml.TimeSpan.from_string(doc, ns="")

        assert ts.begin
        assert ts.begin.resolution == DateTimeResolution.date
        assert ts.begin.dt == dt.date(1876, 8, 1)
        assert ts.end
        assert ts.end.resolution == DateTimeResolution.datetime
        assert ts.end.dt == dt.datetime(1997, 7, 16, 7, 30, 15, tzinfo=tzutc())

    def test_feature_fromstring(self) -> None:
        doc = """<Document xmlns="http://www.opengis.net/kml/2.2">
          <name>Document.kml</name>
          <open>1</open>
          <TimeStamp>
            <when>1997-07-16T10:30:15+03:00</when>
          </TimeStamp>
          <TimeSpan>
            <begin>1876-08-01</begin>
            <end>1997-07-16T07:30:15Z</end>
          </TimeSpan>
        </Document>"""

        d = kml.Document.from_string(doc, ns="")

        assert d.time_stamp is None
        assert d.begin
        assert d.begin.dt == dt.date(1876, 8, 1)
        assert d.end
        assert d.end.dt == dt.datetime(1997, 7, 16, 7, 30, 15, tzinfo=tzutc())

    def test_feature_timespan_end_only(self) -> None:
        """An open-start time span must be written, or map users lose the limit."""
        f = kml.Document()

        f.times = kml.TimeSpan(end=KmlDateTime(dt.date(2000, 1, 1)))

        assert "TimeSpan>" in str(f.to_string())

    def test_timespan_keeps_namespace(self) -> None:
        """A gx:TimeSpan must keep its namespace, or it is written in the wrong one."""
        ts = kml.TimeSpan(ns=kml.config.GXNS)  # ty: ignore[possibly-missing-submodule]

        assert ts.ns == kml.config.GXNS  # ty: ignore[possibly-missing-submodule]

    def test_timespan_keeps_name_spaces(self) -> None:
        """A user's namespace prefixes on a TimeSpan must be kept with the defaults."""
        ts = kml.TimeSpan(name_spaces={"ex": "http://example.com/ns"})

        assert ts.name_spaces["ex"] == "http://example.com/ns"

    def test_timespan_writes_id(self) -> None:
        """The KML Update mechanism can only target a TimeSpan written with its id."""
        ts = kml.TimeSpan(id="span-1", begin=KmlDateTime(dt.date(2000, 1, 1)))

        assert 'id="span-1"' in ts.to_string()

    def test_timespan_repr_round_trip(self) -> None:
        """A user debugging a document can rebuild an equal TimeSpan from its repr."""
        ts = kml.TimeSpan(
            id="span-1",
            begin=KmlDateTime(dt.date(1876, 8, 1)),
            end=KmlDateTime(dt.date(1997, 7, 16)),
        )
        eval_locals = {
            "datetime": dt,
            "DateTimeResolution": DateTimeResolution,
            "fastkml": kml,
        }

        assert eval(repr(ts), {}, eval_locals) == ts  # noqa: S307

    def test_timestamp_keeps_namespace(self) -> None:
        """A gx TimeStamp must not be written back in the default KML namespace."""
        ts = kml.TimeStamp(ns="{http://www.google.com/kml/ext/2.2}")

        assert ts.ns == "{http://www.google.com/kml/ext/2.2}"

    def test_timestamp_keeps_name_spaces(self) -> None:
        """A user's prefixes must be kept so their namespaced elements resolve."""
        ts = kml.TimeStamp(name_spaces={"ex": "{http://example.com/ns}"})

        assert ts.name_spaces["ex"] == "{http://example.com/ns}"

    def test_read_timestamp_id(self) -> None:
        """Without its id a read TimeStamp cannot be targeted by a KML Update."""
        doc = """
        <TimeStamp id="stamp-1">
          <when>1997</when>
        </TimeStamp>
        """

        ts = kml.TimeStamp.from_string(doc, ns="")

        assert ts.id == "stamp-1"

    def test_timestamp_keeps_extra_kwargs(self) -> None:
        """A user's extension data on a TimeStamp must not be silently lost."""
        ts = kml.TimeStamp(extra="value")

        assert ts.extra == "value"

    def test_timestamp_repr_roundtrip(self) -> None:
        """
        A logged TimeStamp repr can be evaluated back into an equal object.

        Otherwise users cannot reconstruct a point in time (see docs/HISTORY.md).
        """
        time_stamp = kml.TimeStamp(timestamp=KmlDateTime(dt.date(2012, 4, 5)))

        restored = eval(  # noqa: S307
            repr(time_stamp),
            {},
            {
                "fastkml": kml,
                "datetime": dt,
                "DateTimeResolution": DateTimeResolution,
            },
        )

        assert restored == time_stamp

    def test_timespan_keeps_extra_kwargs(self) -> None:
        """No business rule could be found for this behaviour."""
        ts = kml.TimeSpan(custom="value")

        assert ts.custom == "value"


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """Test with pyuppsala."""


class TestLeptris(Leptris, TestStdLibrary):
    """Test with leptris."""
