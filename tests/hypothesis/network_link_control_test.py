# Copyright (C) 2024  Christian Ledermann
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
"""Hypothesis tests for the fastkml.network_link_control module."""

from hypothesis import HealthCheck
from hypothesis import given
from hypothesis import settings
from hypothesis import strategies as st

import fastkml
import fastkml.enums
import fastkml.model
import fastkml.views
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.hypothesis.common import assert_repr_roundtrip
from tests.hypothesis.common import assert_str_roundtrip
from tests.hypothesis.common import assert_str_roundtrip_terse
from tests.hypothesis.common import assert_str_roundtrip_verbose
from tests.hypothesis.strategies import kml_datetimes
from tests.hypothesis.strategies import xml_text


class TestLxml(Lxml):
    @given(
        min_refresh_period=st.one_of(
            st.none(),
            st.floats(allow_nan=False, allow_infinity=False).filter(lambda x: x != 0),
        ),
        max_session_length=st.one_of(
            st.none(),
            st.floats(allow_nan=False, allow_infinity=False).filter(lambda x: x != -1),
        ),
        cookie=st.one_of(st.none(), xml_text()),
        message=st.one_of(st.none(), xml_text()),
        link_name=st.one_of(st.none(), xml_text()),
        link_description=st.one_of(st.none(), xml_text()),
        link_snippet=st.one_of(st.none(), xml_text()),
        expires=st.one_of(
            st.none(),
            kml_datetimes(),
        ),
        view=st.one_of(
            st.none(),
            st.builds(
                fastkml.views.Camera,
                longitude=st.floats(
                    allow_nan=False,
                    allow_infinity=False,
                    min_value=-180,
                    max_value=180,
                ).filter(lambda x: x != 0),
                latitude=st.floats(
                    allow_nan=False,
                    allow_infinity=False,
                    min_value=-90,
                    max_value=90,
                ).filter(lambda x: x != 0),
                altitude=st.floats(allow_nan=False, allow_infinity=False).filter(
                    lambda x: x != 0,
                ),
            ),
            st.builds(
                fastkml.views.LookAt,
                longitude=st.floats(
                    allow_nan=False,
                    allow_infinity=False,
                    min_value=-180,
                    max_value=180,
                ).filter(lambda x: x != 0),
                latitude=st.floats(
                    allow_nan=False,
                    allow_infinity=False,
                    min_value=-90,
                    max_value=90,
                ).filter(lambda x: x != 0),
                altitude=st.floats(allow_nan=False, allow_infinity=False).filter(
                    lambda x: x != 0,
                ),
            ),
        ),
    )
    def test_fuzz_network_link_control(
        self,
        min_refresh_period: float | None,
        max_session_length: float | None,
        cookie: str | None,
        message: str | None,
        link_name: str | None,
        link_description: str | None,
        link_snippet: str | None,
        expires: fastkml.KmlDateTime | None,
        view: fastkml.Camera | fastkml.LookAt | None,
    ) -> None:
        nlc = fastkml.NetworkLinkControl(
            min_refresh_period=min_refresh_period,
            max_session_length=max_session_length,
            cookie=cookie,
            message=message,
            link_name=link_name,
            link_description=link_description,
            link_snippet=link_snippet,
            expires=expires,
            view=view,
        )

        assert_repr_roundtrip(nlc)
        assert_str_roundtrip(nlc)
        assert_str_roundtrip_terse(nlc)
        assert_str_roundtrip_verbose(nlc)

    @given(
        target_href=st.from_regex(
            r"https?://[a-z0-9]+\.[a-z]{2,}(/[a-z0-9]*)*\.kml",
            fullmatch=True,
        ),
    )
    def test_fuzz_update(
        self,
        target_href: str,
    ) -> None:
        delete = fastkml.Delete(objects=[fastkml.Placemark(target_id="pm1")])
        update = fastkml.Update(target_href=target_href, operations=[delete])

        assert_repr_roundtrip(update)
        assert_str_roundtrip(update)
        assert_str_roundtrip_terse(update)
        assert_str_roundtrip_verbose(update)

    @given(
        target_href=st.from_regex(
            r"https?://[a-z0-9]+\.[a-z]{2,}(/[a-z0-9]*)*\.kml",
            fullmatch=True,
        ),
        placemark_name=st.one_of(st.none(), xml_text()),
    )
    def test_fuzz_update_with_change(
        self,
        target_href: str,
        placemark_name: str | None,
    ) -> None:
        placemark = fastkml.Placemark(
            id="pm1",
            target_id="pm1",
            name=placemark_name,
        )
        change = fastkml.Change(objects=[placemark])
        update = fastkml.Update(
            target_href=target_href,
            operations=[change],
        )

        assert_repr_roundtrip(update)
        assert_str_roundtrip(update)
        assert_str_roundtrip_terse(update)
        assert_str_roundtrip_verbose(update)

    @given(
        target_href=st.from_regex(
            r"https?://[a-z0-9]+\.[a-z]{2,}(/[a-z0-9]*)*\.kml",
            fullmatch=True,
        ),
        placemark_name=st.one_of(st.none(), xml_text()),
    )
    def test_fuzz_network_link_control_with_update(
        self,
        target_href: str,
        placemark_name: str | None,
    ) -> None:
        placemark = fastkml.Placemark(
            id="pm1",
            target_id="pm1",
            name=placemark_name,
        )
        change = fastkml.Change(objects=[placemark])
        update = fastkml.Update(
            target_href=target_href,
            operations=[change],
        )
        nlc = fastkml.NetworkLinkControl(update=update)

        assert_repr_roundtrip(nlc)
        assert_str_roundtrip(nlc)
        assert_str_roundtrip_terse(nlc)
        assert_str_roundtrip_verbose(nlc)


class TestPyuppsala(Pyuppsala, TestLxml):
    # Reusing `TestLxml`'s hypothesis-wrapped test methods (rather than
    # duplicating their `@given` strategies and bodies) makes hypothesis flag
    # `HealthCheck.differing_executors`, since the same underlying test
    # function is now invoked from two classes. That's exactly what's
    # happening here, deliberately, so it's suppressed rather than avoided.
    test_fuzz_network_link_control = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_network_link_control)
    test_fuzz_update = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_update)
    test_fuzz_update_with_change = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_update_with_change)
    test_fuzz_network_link_control_with_update = settings(
        suppress_health_check=[HealthCheck.differing_executors],
    )(TestLxml.test_fuzz_network_link_control_with_update)


class TestLeptris(Leptris, TestLxml):
    """Test with leptris."""
