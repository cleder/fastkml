# Copyright (C) 2026  Christian Ledermann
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

"""Test the enums."""

import pytest

from fastkml.enums import ColorMode
from fastkml.enums import DateTimeResolution


class TestRelaxedEnum:
    def test_unknown_value_error_names_value_and_known_values(self) -> None:
        """
        Unknown value error names value and known values.

        A user whose KML or code supplies an unsupported enum value must be told
        which value was rejected, for which enum, and which values are accepted.
        """
        with pytest.raises(ValueError) as exc_info:  # noqa: PT011
            ColorMode("Unknown")

        assert str(exc_info.value) == (
            "Unknown value 'Unknown' for ColorMode. Known values are normal, random."
        )

    @pytest.mark.parametrize("value", [5, b"date"])
    def test_non_string_resolution(self, value: object) -> None:
        """Reject non-string resolutions with the same error as unknown strings."""
        with pytest.raises(ValueError) as exc_info:  # noqa: PT011
            DateTimeResolution(value)

        assert str(exc_info.value) == (
            f"Unknown value {value!r} for DateTimeResolution. "
            "Known values are dateTime, date, gYearMonth, gYear."
        )
