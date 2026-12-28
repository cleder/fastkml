# Copyright (C) 2021  Christian Ledermann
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

"""Test the Atom classes."""

from fastkml import atom
from tests.base import Leptris
from tests.base import Lxml
from tests.base import Pyuppsala
from tests.base import StdLibrary


class TestStdLibrary(StdLibrary):
    """Test with the standard library."""

    def test_atom_link_ns(self) -> None:
        link = atom.Link()
        assert link.to_string().startswith(
            '<atom:link xmlns:atom="http://www.w3.org/2005/Atom"',
        )

    def test_atom_link(self) -> None:
        link = atom.Link(
            ns="{http://www.w3.org/2005/Atom}",
            href="#here",
            rel="alternate",
            type="text/html",
            hreflang="en",
            title="Title",
            length=3456,
        )

        serialized = link.to_string()

        assert '<atom:link xmlns:atom="http://www.w3.org/2005/Atom"' in serialized
        assert 'href="#here"' in serialized
        assert 'rel="alternate"' in serialized
        assert 'type="text/html"' in serialized
        assert 'hreflang="en"' in serialized
        assert 'title="Title"' in serialized
        assert 'length="3456"' in serialized

    def test_atom_link_round_trip(self) -> None:
        link = atom.Link(
            ns="{http://www.w3.org/2005/Atom}",
            href="#here",
            rel="alternate",
            type="text/html",
            hreflang="en",
            title="Title",
            length=3456,
        )

        link2 = atom.Link.from_string(link.to_string())

        assert link == link2
        assert link.to_string() == link2.to_string()
        assert repr(link) == repr(link2)

    def test_atom_link_read(self) -> None:
        link = atom.Link.from_string(
            '<atom:link xmlns:atom="http://www.w3.org/2005/Atom" '
            'href="#here" rel="alternate" type="text/html" hreflang="en" '
            'title="Title" length="3456" />',
        )
        assert link.href == "#here"
        assert link.rel == "alternate"
        assert link.type == "text/html"
        assert link.hreflang == "en"
        assert link.title == "Title"
        assert link.length == 3456

    def test_atom_link_read_no_href(self) -> None:
        link = atom.Link.from_string(
            '<atom:link xmlns:atom="http://www.w3.org/2005/Atom" '
            'rel="alternate" type="text/html" hreflang="en" '
            'title="Title" length="3456" />',
        )
        assert link.href is None

    def test_atom_person_ns(self) -> None:
        ns = "{http://www.opengis.net/kml/2.2}"
        p = atom._Person(ns=ns)
        assert p.ns == ns

    def test_atom_author(self) -> None:
        a = atom.Author(
            ns="{http://www.w3.org/2005/Atom}",
            name="Nobody",
            uri="http://localhost",
            email="cl@donotreply.com",
        )

        serialized = a.to_string()
        assert '<atom:author xmlns:atom="http://www.w3.org/2005/Atom">' in serialized
        assert "<atom:name>Nobody</atom:name>" in serialized
        assert "<atom:uri>http://localhost</atom:uri>" in serialized
        assert "<atom:email>cl@donotreply.com</atom:email>" in serialized
        assert "</atom:author>" in serialized

    def test_atom_author_read(self) -> None:
        a = atom.Author.from_string(
            '<atom:author xmlns:atom="http://www.w3.org/2005/Atom">'
            "<atom:name>Nobody</atom:name><atom:uri>http://localhost</atom:uri>"
            "<atom:email>cl@donotreply.com</atom:email></atom:author>",
            ns="{http://www.w3.org/2005/Atom}",
        )

        assert a.name == "Nobody"
        assert a.uri == "http://localhost"
        assert a.email == "cl@donotreply.com"

    def test_atom_author_round_trip(self) -> None:
        a = atom.Author(
            ns="{http://www.w3.org/2005/Atom}",
            name="Nobody",
            uri="http://localhost",
            email="cl@donotreply.com",
        )

        a2 = atom.Author.from_string(a.to_string())

        assert a == a2
        assert a.to_string() == a2.to_string()
        assert repr(a) == repr(a2)

    def test_atom_contributor_read_no_name(self) -> None:
        a = atom.Contributor.from_string(
            '<atom:contributor xmlns:atom="http://www.w3.org/2005/Atom">'
            "<atom:uri>http://localhost</atom:uri>"
            "<atom:email>cl@donotreply.com</atom:email></atom:contributor>",
            ns="{http://www.w3.org/2005/Atom}",
        )

        assert a.name is None
        assert a.uri == "http://localhost"
        assert a.email == "cl@donotreply.com"

    def test_atom_contributor_no_name(self) -> None:
        a = atom.Contributor(uri="http://localhost", email="cl@donotreply.com")

        assert a.name is None
        assert "atom:name" not in a.to_string()

    def test_atom_contributor_roundtrip(self) -> None:
        a = atom.Contributor(
            ns="{http://www.w3.org/2005/Atom}",
            name="Nobody",
            uri="http://localhost",
            email="cl@donotreply.com",
        )

        a2 = atom.Contributor.from_string(a.to_string())

        assert a == a2
        assert a.to_string() == a2.to_string()
        assert repr(a) == repr(a2)

    def test_atom_link_keeps_extra_kwargs(self) -> None:
        """
        A user's extra keyword arguments on an Atom link must not be silently lost.

        Source: fastkml/atom.py, Link.__init__ ("Additional keyword arguments").
        """
        link = atom.Link(href="#here", custom_attribute="value")

        assert link.custom_attribute == "value"

    def test_atom_link_explicit_ns(self) -> None:
        """
        Atom link explicit ns.

        A caller's or parser's namespace on an Atom link must be kept, else it is
        written under the default Atom namespace.

        Source: fastkml/atom.py, Link.__init__ ("The namespace of the Link object").
        """
        ns = "{http://example.com/atom}"

        link = atom.Link(ns=ns)

        assert link.ns == ns

    def test_atom_link_custom_name_spaces(self) -> None:
        """
        Atom link custom name spaces.

        A user's atom namespace mapping on a link must be honoured, else the link
        is written under the default Atom namespace instead of theirs.

        Source: docs/architecture.md.
        """
        ns = "{http://example.com/atom}"

        link = atom.Link(name_spaces={"atom": ns})

        assert link.name_spaces["atom"] == ns
        assert link.ns == ns

    def test_atom_author_custom_name_spaces(self) -> None:
        """
        A user's atom namespace mapping on an author must not revert to the default.

        Source: docs/architecture.md.
        """
        ns = "{http://example.com/atom}"

        a = atom.Author(name_spaces={"atom": ns})

        assert a.name_spaces["atom"] == ns
        assert a.ns == ns

    def test_atom_author_keeps_extra_kwargs(self) -> None:
        """
        Extra author fields, e.g. from a registry extension, must not be lost.

        Source: docs/registry_and_serialization.md.
        """
        a = atom.Author(name="Nobody", nickname="Nemo")

        assert a.nickname == "Nemo"


class TestLxml(Lxml, TestStdLibrary):
    """Test with lxml."""


class TestPyuppsala(Pyuppsala, TestStdLibrary):
    """Test with pyuppsala."""


class TestLeptris(Leptris, TestStdLibrary):
    """Test with leptris."""
