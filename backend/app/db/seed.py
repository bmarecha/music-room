import argparse
import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import or_, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.event import (
    Event,
    EventInvitation,
    EventInvitationStatus,
    EventLicenseRestriction,
    EventVisibility,
    EventVote,
)
from app.models.playlist import (
    Playlist,
    PlaylistCollaborator,
    PlaylistCollaboratorRole,
    PlaylistLicenseRestriction,
    PlaylistTrack,
    PlaylistVisibility,
)
from app.models.track import Track
from app.models.user import (
    Friendship,
    FriendshipStatus,
    PreferenceType,
    SubscriptionType,
    User,
    UserMusicPreference,
    VisibilityLevel,
)

logger = logging.getLogger("musicroom.seed")

DEV_PASSWORD = "Password123!"


@dataclass(frozen=True)
class SeedUserSpec:
    key: str
    email: str
    public_name: str
    bio: str
    birthdate: date
    subscription_type: SubscriptionType = SubscriptionType.FREE
    is_email_validated: bool = True
    bio_visibility: VisibilityLevel = VisibilityLevel.FRIENDS
    birthdate_visibility: VisibilityLevel = VisibilityLevel.PRIVATE
    music_preferences_visibility: VisibilityLevel = VisibilityLevel.PUBLIC
    friends_visibility: VisibilityLevel = VisibilityLevel.FRIENDS
    genres: tuple[str, ...] = ()
    artists: tuple[str, ...] = ()


USERS: tuple[SeedUserSpec, ...] = (
    SeedUserSpec(
        key="alice",
        email="alice@musicroom.dev",
        public_name="Alice",
        bio="Synthwave, French touch and late-night vinyl sessions.",
        birthdate=date(1997, 4, 12),
        subscription_type=SubscriptionType.PAID,
        bio_visibility=VisibilityLevel.PUBLIC,
        friends_visibility=VisibilityLevel.PUBLIC,
        genres=("Electronic", "Synthwave", "Indie Pop"),
        artists=("Daft Punk", "Justice", "Phoenix"),
    ),
    SeedUserSpec(
        key="bob",
        email="bob@musicroom.dev",
        public_name="Bob",
        bio="Crate digger, basslines and festival soundtracks.",
        birthdate=date(1996, 9, 3),
        subscription_type=SubscriptionType.FREE,
        bio_visibility=VisibilityLevel.FRIENDS,
        friends_visibility=VisibilityLevel.FRIENDS,
        genres=("Hip-Hop", "House", "Funk"),
        artists=("Kendrick Lamar", "Kaytranada", "Anderson .Paak"),
    ),
    SeedUserSpec(
        key="charlie",
        email="charlie@musicroom.dev",
        public_name="Charlie",
        bio="Indie rock & acoustic mornings.",
        birthdate=date(1998, 1, 22),
        subscription_type=SubscriptionType.PAID,
        bio_visibility=VisibilityLevel.PUBLIC,
        genres=("Indie Rock", "Alternative"),
        artists=("Tame Impala", "Arctic Monkeys"),
    ),
    SeedUserSpec(
        key="diana",
        email="diana@musicroom.dev",
        public_name="Diana",
        bio="Nu-disco and soulful house all weekend.",
        birthdate=date(1995, 11, 8),
        genres=("Disco", "Soul", "House"),
        artists=("Parcels", "Disclosure", "Jungle"),
    ),
    SeedUserSpec(
        key="ethan",
        email="ethan@musicroom.dev",
        public_name="Ethan",
        bio="Jazz fusion & lo-fi beats.",
        birthdate=date(1999, 6, 17),
        genres=("Jazz", "Lo-Fi"),
        artists=("Robert Glasper", "Nujabes"),
    ),
    SeedUserSpec(
        key="fiona",
        email="fiona@musicroom.dev",
        public_name="Fiona",
        bio="Dream pop and shoegaze collector.",
        birthdate=date(1997, 8, 29),
        subscription_type=SubscriptionType.PAID,
        bio_visibility=VisibilityLevel.FRIENDS,
        birthdate_visibility=VisibilityLevel.PRIVATE,
        music_preferences_visibility=VisibilityLevel.PUBLIC,
        friends_visibility=VisibilityLevel.FRIENDS,
        genres=("Dream Pop", "Shoegaze"),
        artists=("Beach House", "M83"),
    ),
    SeedUserSpec(
        key="gaetan",
        email="gaetan@musicroom.dev",
        public_name="Gaetan",
        bio="Backend beats and techno grooves.",
        birthdate=date(1996, 2, 14),
        subscription_type=SubscriptionType.PAID,
        genres=("Techno", "Electro"),
        artists=("Moderat", "Bicep"),
    ),
    SeedUserSpec(
        key="hugo",
        email="hugo@musicroom.dev",
        public_name="Hugo",
        bio="Classic rock & 70s funk.",
        birthdate=date(1994, 12, 5),
        genres=("Rock", "Funk"),
        artists=("Fleetwood Mac", "Stevie Wonder"),
    ),
    SeedUserSpec(
        key="ines",
        email="ines@musicroom.dev",
        public_name="Ines",
        bio="R&B and neo-soul playlists.",
        birthdate=date(1998, 5, 19),
        genres=("R&B", "Neo-Soul"),
        artists=("Frank Ocean", "SZA"),
    ),
    SeedUserSpec(
        key="julien",
        email="julien@musicroom.dev",
        public_name="Julien",
        bio="French rap & electro.",
        birthdate=date(1999, 3, 27),
        genres=("French Rap", "Electronic"),
        artists=("Orelsan", "Stromae"),
    ),
    SeedUserSpec(
        key="kenza",
        email="kenza@musicroom.dev",
        public_name="Kenza",
        bio="Afrobeats and dancehall energy.",
        birthdate=date(1997, 10, 11),
        subscription_type=SubscriptionType.PAID,
        genres=("Afrobeats", "R&B"),
        artists=("Burna Boy", "Wizkid"),
    ),
    SeedUserSpec(
        key="lucas",
        email="lucas@musicroom.dev",
        public_name="Lucas",
        bio="Drum & bass and UK garage.",
        birthdate=date(1996, 7, 4),
        genres=("Drum & Bass", "UK Garage"),
        artists=("Fred again..", "Four Tet"),
    ),
    SeedUserSpec(
        key="maya",
        email="maya@musicroom.dev",
        public_name="Maya",
        bio="Pop & indie folk.",
        birthdate=date(2000, 2, 2),
        genres=("Pop", "Indie Folk"),
        artists=("Lorde", "Bon Iver"),
    ),
    SeedUserSpec(
        key="noah",
        email="noah@musicroom.dev",
        public_name="Noah",
        bio="Boom bap and 90s classics.",
        birthdate=date(1995, 4, 30),
        genres=("Hip-Hop", "Boom Bap"),
        artists=("Nas", "MF DOOM"),
    ),
    SeedUserSpec(
        key="olivia",
        email="olivia@musicroom.dev",
        public_name="Olivia",
        bio="Ambient soundscapes and film scores.",
        birthdate=date(1998, 9, 15),
        bio_visibility=VisibilityLevel.PRIVATE,
        genres=("Ambient", "Soundtrack"),
        artists=("Jon Hopkins", "Max Richter"),
    ),
    SeedUserSpec(
        key="paul",
        email="paul@musicroom.dev",
        public_name="Paul",
        bio="Metal and progressive rock.",
        birthdate=date(1994, 6, 21),
        bio_visibility=VisibilityLevel.FRIENDS,
        birthdate_visibility=VisibilityLevel.PRIVATE,
        music_preferences_visibility=VisibilityLevel.PUBLIC,
        friends_visibility=VisibilityLevel.FRIENDS,
        genres=("Metal", "Prog Rock"),
        artists=("Gojira", "Tool"),
    ),
    SeedUserSpec(
        key="quentin",
        email="quentin@musicroom.dev",
        public_name="Quentin",
        bio="Minimal house & deep grooves.",
        birthdate=date(1997, 1, 9),
        genres=("Minimal", "Deep House"),
        artists=("Peggy Gou", "Folamour"),
    ),
    SeedUserSpec(
        key="rose",
        email="rose@musicroom.dev",
        public_name="Rose",
        bio="Bossa nova & acoustic chill.",
        birthdate=date(1999, 11, 25),
        genres=("Bossa Nova", "Jazz"),
        artists=("Stan Getz", "Khruangbin"),
    ),
    SeedUserSpec(
        key="sam",
        email="sam@musicroom.dev",
        public_name="Sam",
        bio="New account waiting for email verification.",
        birthdate=date(2001, 3, 8),
        is_email_validated=False,
        genres=("Pop", "Dance"),
        artists=("Dua Lipa", "The Weeknd"),
    ),
    SeedUserSpec(
        key="tara",
        email="tara@musicroom.dev",
        public_name="Tara",
        bio="Unverified test account.",
        birthdate=date(2001, 7, 19),
        is_email_validated=False,
        genres=("Indie", "Electronic"),
        artists=("Caribou", "Metronomy"),
    ),
)

# (sender_key, receiver_key, status)
FRIENDSHIPS: tuple[tuple[str, str, FriendshipStatus], ...] = (
    # Alice & Bob are friends
    ("alice", "bob", FriendshipStatus.ACCEPTED),
    # Common friends of Alice and Bob
    ("alice", "charlie", FriendshipStatus.ACCEPTED),
    ("alice", "diana", FriendshipStatus.ACCEPTED),
    ("alice", "ethan", FriendshipStatus.ACCEPTED),
    ("alice", "fiona", FriendshipStatus.ACCEPTED),
    ("bob", "charlie", FriendshipStatus.ACCEPTED),
    ("bob", "diana", FriendshipStatus.ACCEPTED),
    ("bob", "ethan", FriendshipStatus.ACCEPTED),
    ("bob", "fiona", FriendshipStatus.ACCEPTED),
    # Alice-only friends
    ("alice", "gaetan", FriendshipStatus.ACCEPTED),
    ("alice", "hugo", FriendshipStatus.ACCEPTED),
    ("alice", "ines", FriendshipStatus.ACCEPTED),
    ("alice", "julien", FriendshipStatus.ACCEPTED),
    # Bob-only friends
    ("bob", "kenza", FriendshipStatus.ACCEPTED),
    ("bob", "lucas", FriendshipStatus.ACCEPTED),
    ("bob", "maya", FriendshipStatus.ACCEPTED),
    ("bob", "noah", FriendshipStatus.ACCEPTED),
    # Pending invites involving Alice & Bob
    ("alice", "olivia", FriendshipStatus.PENDING),  # sent by Alice
    ("paul", "alice", FriendshipStatus.PENDING),  # received by Alice
    ("bob", "quentin", FriendshipStatus.PENDING),  # sent by Bob
    ("rose", "bob", FriendshipStatus.PENDING),  # received by Bob
    # Background social graph
    ("charlie", "diana", FriendshipStatus.ACCEPTED),
    ("fiona", "charlie", FriendshipStatus.ACCEPTED),
    ("gaetan", "hugo", FriendshipStatus.ACCEPTED),
    ("kenza", "lucas", FriendshipStatus.ACCEPTED),
    ("ines", "maya", FriendshipStatus.ACCEPTED),
    ("paul", "hugo", FriendshipStatus.ACCEPTED),
    ("paul", "quentin", FriendshipStatus.ACCEPTED),
)

TRACKS: tuple[dict[str, str | int], ...] = (
    {
        "id": "track-01",
        "title": "One More Time",
        "artist": "Daft Punk",
        "album": "Discovery",
        "duration_ms": 320000,
    },
    {
        "id": "track-02",
        "title": "Get Lucky",
        "artist": "Daft Punk",
        "album": "Random Access Memories",
        "duration_ms": 248000,
    },
    {
        "id": "track-03",
        "title": "D.A.N.C.E.",
        "artist": "Justice",
        "album": "Cross",
        "duration_ms": 242000,
    },
    {
        "id": "track-04",
        "title": "Genesis",
        "artist": "Justice",
        "album": "Cross",
        "duration_ms": 234000,
    },
    {
        "id": "track-05",
        "title": "1901",
        "artist": "Phoenix",
        "album": "Wolfgang Amadeus Phoenix",
        "duration_ms": 193000,
    },
    {
        "id": "track-06",
        "title": "Lisztomania",
        "artist": "Phoenix",
        "album": "Wolfgang Amadeus Phoenix",
        "duration_ms": 241000,
    },
    {
        "id": "track-07",
        "title": "Midnight City",
        "artist": "M83",
        "album": "Hurry Up, We're Dreaming",
        "duration_ms": 243000,
    },
    {
        "id": "track-08",
        "title": "Wait",
        "artist": "M83",
        "album": "Hurry Up, We're Dreaming",
        "duration_ms": 343000,
    },
    {
        "id": "track-09",
        "title": "Nightcall",
        "artist": "Kavinsky",
        "album": "OutRun",
        "duration_ms": 258000,
    },
    {
        "id": "track-10",
        "title": "Let It Happen",
        "artist": "Tame Impala",
        "album": "Currents",
        "duration_ms": 467000,
    },
    {
        "id": "track-11",
        "title": "The Less I Know The Better",
        "artist": "Tame Impala",
        "album": "Currents",
        "duration_ms": 216000,
    },
    {
        "id": "track-12",
        "title": "Borderline",
        "artist": "Tame Impala",
        "album": "The Slow Rush",
        "duration_ms": 237000,
    },
    {
        "id": "track-13",
        "title": "Do I Wanna Know?",
        "artist": "Arctic Monkeys",
        "album": "AM",
        "duration_ms": 272000,
    },
    {
        "id": "track-14",
        "title": "R U Mine?",
        "artist": "Arctic Monkeys",
        "album": "AM",
        "duration_ms": 201000,
    },
    {
        "id": "track-15",
        "title": "Busy Earnin'",
        "artist": "Jungle",
        "album": "Jungle",
        "duration_ms": 181000,
    },
    {
        "id": "track-16",
        "title": "Back on 74",
        "artist": "Jungle",
        "album": "Volcano",
        "duration_ms": 209000,
    },
    {
        "id": "track-17",
        "title": "Tieduprightnow",
        "artist": "Parcels",
        "album": "Parcels",
        "duration_ms": 250000,
    },
    {
        "id": "track-18",
        "title": "Latch",
        "artist": "Disclosure",
        "album": "Settle",
        "duration_ms": 255000,
    },
    {
        "id": "track-19",
        "title": "When a Fire Starts to Burn",
        "artist": "Disclosure",
        "album": "Settle",
        "duration_ms": 283000,
    },
    {
        "id": "track-20",
        "title": "10%",
        "artist": "Kaytranada",
        "album": "Bubba",
        "duration_ms": 186000,
    },
    {
        "id": "track-21",
        "title": "Glowed Up",
        "artist": "Kaytranada",
        "album": "99.9%",
        "duration_ms": 248000,
    },
    {
        "id": "track-22",
        "title": "HUMBLE.",
        "artist": "Kendrick Lamar",
        "album": "DAMN.",
        "duration_ms": 177000,
    },
    {
        "id": "track-23",
        "title": "Money Trees",
        "artist": "Kendrick Lamar",
        "album": "good kid, m.A.A.d city",
        "duration_ms": 386000,
    },
    {
        "id": "track-24",
        "title": "Come Down",
        "artist": "Anderson .Paak",
        "album": "Malibu",
        "duration_ms": 176000,
    },
    {
        "id": "track-25",
        "title": "Dang!",
        "artist": "Mac Miller",
        "album": "The Divine Feminine",
        "duration_ms": 305000,
    },
    {"id": "track-26", "title": "Glue", "artist": "Bicep", "album": "Bicep", "duration_ms": 269000},
    {
        "id": "track-27",
        "title": "Apricots",
        "artist": "Bicep",
        "album": "Isles",
        "duration_ms": 246000,
    },
    {
        "id": "track-28",
        "title": "A New Error",
        "artist": "Moderat",
        "album": "Moderat",
        "duration_ms": 367000,
    },
    {
        "id": "track-29",
        "title": "Bad Kingdom",
        "artist": "Moderat",
        "album": "II",
        "duration_ms": 262000,
    },
    {
        "id": "track-30",
        "title": "Delilah (pull me out of this)",
        "artist": "Fred again..",
        "album": "Actual Life 3",
        "duration_ms": 251000,
    },
    {
        "id": "track-31",
        "title": "Turn On The Lights again..",
        "artist": "Fred again..",
        "album": "USB",
        "duration_ms": 267000,
    },
    {
        "id": "track-32",
        "title": "Baby Again..",
        "artist": "Fred again..",
        "album": "USB",
        "duration_ms": 319000,
    },
    {
        "id": "track-33",
        "title": "Looking at Your Pager",
        "artist": "KH (Four Tet)",
        "album": "Three Drums",
        "duration_ms": 300000,
    },
    {
        "id": "track-34",
        "title": "Dreams",
        "artist": "Fleetwood Mac",
        "album": "Rumours",
        "duration_ms": 257000,
    },
    {
        "id": "track-35",
        "title": "Superstition",
        "artist": "Stevie Wonder",
        "album": "Talking Book",
        "duration_ms": 266000,
    },
    {
        "id": "track-36",
        "title": "Pink + White",
        "artist": "Frank Ocean",
        "album": "Blonde",
        "duration_ms": 184000,
    },
    {
        "id": "track-37",
        "title": "Nights",
        "artist": "Frank Ocean",
        "album": "Blonde",
        "duration_ms": 307000,
    },
    {
        "id": "track-38",
        "title": "Kill Bill",
        "artist": "SZA",
        "album": "SOS",
        "duration_ms": 153000,
    },
    {"id": "track-39", "title": "Snooze", "artist": "SZA", "album": "SOS", "duration_ms": 201000},
    {
        "id": "track-40",
        "title": "Basique",
        "artist": "Orelsan",
        "album": "La fête est finie",
        "duration_ms": 164000,
    },
    {
        "id": "track-41",
        "title": "Papaoutai",
        "artist": "Stromae",
        "album": "Racine carrée",
        "duration_ms": 232000,
    },
    {
        "id": "track-42",
        "title": "Last Last",
        "artist": "Burna Boy",
        "album": "Love, Damini",
        "duration_ms": 172000,
    },
    {
        "id": "track-43",
        "title": "Essence",
        "artist": "Wizkid",
        "album": "Made in Lagos",
        "duration_ms": 248000,
    },
    {
        "id": "track-44",
        "title": "Space Song",
        "artist": "Beach House",
        "album": "Depression Cherry",
        "duration_ms": 320000,
    },
    {
        "id": "track-45",
        "title": "Myth",
        "artist": "Beach House",
        "album": "Bloom",
        "duration_ms": 258000,
    },
    {
        "id": "track-46",
        "title": "The Look",
        "artist": "Metronomy",
        "album": "The English Riviera",
        "duration_ms": 277000,
    },
    {
        "id": "track-47",
        "title": "Can't Do Without You",
        "artist": "Caribou",
        "album": "Our Love",
        "duration_ms": 236000,
    },
    {
        "id": "track-48",
        "title": "(It Goes Like) Nanana",
        "artist": "Peggy Gou",
        "album": "I Hear You",
        "duration_ms": 231000,
    },
    {
        "id": "track-49",
        "title": "Time (You and I)",
        "artist": "Khruangbin",
        "album": "Mordechai",
        "duration_ms": 342000,
    },
    {
        "id": "track-50",
        "title": "Blinding Lights",
        "artist": "The Weeknd",
        "album": "After Hours",
        "duration_ms": 200000,
    },
)


@dataclass(frozen=True)
class SeedPlaylistSpec:
    title: str
    creator_key: str
    visibility: PlaylistVisibility
    license_restriction: PlaylistLicenseRestriction
    collaborators: tuple[tuple[str, PlaylistCollaboratorRole], ...]
    tracks: tuple[tuple[str, str], ...]  # (track_id, added_by_key)


PLAYLISTS: tuple[SeedPlaylistSpec, ...] = (
    SeedPlaylistSpec(
        title="Road Trip Classics",
        creator_key="alice",
        visibility=PlaylistVisibility.public,
        license_restriction=PlaylistLicenseRestriction.everyone_edit,
        collaborators=(
            ("bob", PlaylistCollaboratorRole.editor),
            ("charlie", PlaylistCollaboratorRole.editor),
            ("diana", PlaylistCollaboratorRole.editor),
        ),
        tracks=(
            ("track-01", "alice"),
            ("track-05", "alice"),
            ("track-10", "bob"),
            ("track-13", "charlie"),
            ("track-17", "diana"),
            ("track-34", "alice"),
            ("track-35", "bob"),
            ("track-46", "alice"),
            ("track-49", "diana"),
            ("track-50", "charlie"),
        ),
    ),
    SeedPlaylistSpec(
        title="Studio Late Night",
        creator_key="alice",
        visibility=PlaylistVisibility.private,
        license_restriction=PlaylistLicenseRestriction.invited_only_edit,
        collaborators=(
            ("bob", PlaylistCollaboratorRole.editor),
            ("fiona", PlaylistCollaboratorRole.editor),
            ("ethan", PlaylistCollaboratorRole.viewer),
        ),
        tracks=(
            ("track-03", "alice"),
            ("track-07", "fiona"),
            ("track-09", "alice"),
            ("track-26", "bob"),
            ("track-28", "alice"),
            ("track-36", "fiona"),
            ("track-44", "alice"),
            ("track-47", "bob"),
        ),
    ),
    SeedPlaylistSpec(
        title="Alice Indie Vault",
        creator_key="alice",
        visibility=PlaylistVisibility.private,
        license_restriction=PlaylistLicenseRestriction.invited_only_edit,
        collaborators=(
            ("gaetan", PlaylistCollaboratorRole.editor),
            ("ines", PlaylistCollaboratorRole.editor),
        ),
        tracks=(
            ("track-06", "alice"),
            ("track-08", "alice"),
            ("track-12", "gaetan"),
            ("track-37", "ines"),
            ("track-45", "alice"),
            ("track-46", "gaetan"),
            ("track-47", "alice"),
        ),
    ),
    SeedPlaylistSpec(
        title="Bob Workout Mix",
        creator_key="bob",
        visibility=PlaylistVisibility.public,
        license_restriction=PlaylistLicenseRestriction.everyone_edit,
        collaborators=(
            ("kenza", PlaylistCollaboratorRole.editor),
            ("lucas", PlaylistCollaboratorRole.editor),
        ),
        tracks=(
            ("track-04", "bob"),
            ("track-14", "bob"),
            ("track-19", "lucas"),
            ("track-22", "bob"),
            ("track-24", "bob"),
            ("track-31", "lucas"),
            ("track-32", "lucas"),
            ("track-40", "bob"),
            ("track-42", "kenza"),
        ),
    ),
    SeedPlaylistSpec(
        title="Bob Secret Beats",
        creator_key="bob",
        visibility=PlaylistVisibility.private,
        license_restriction=PlaylistLicenseRestriction.invited_only_edit,
        collaborators=(
            ("alice", PlaylistCollaboratorRole.viewer),
            ("maya", PlaylistCollaboratorRole.editor),
        ),
        tracks=(
            ("track-20", "bob"),
            ("track-21", "bob"),
            ("track-25", "maya"),
            ("track-30", "bob"),
            ("track-38", "maya"),
            ("track-43", "bob"),
        ),
    ),
    SeedPlaylistSpec(
        title="Bob & Crew Hip-Hop",
        creator_key="bob",
        visibility=PlaylistVisibility.private,
        license_restriction=PlaylistLicenseRestriction.invited_only_edit,
        collaborators=(
            ("noah", PlaylistCollaboratorRole.editor),
            ("kenza", PlaylistCollaboratorRole.editor),
        ),
        tracks=(
            ("track-22", "bob"),
            ("track-23", "noah"),
            ("track-24", "bob"),
            ("track-25", "noah"),
            ("track-36", "kenza"),
            ("track-39", "kenza"),
            ("track-40", "bob"),
        ),
    ),
    SeedPlaylistSpec(
        title="Community Top Picks",
        creator_key="charlie",
        visibility=PlaylistVisibility.public,
        license_restriction=PlaylistLicenseRestriction.everyone_edit,
        collaborators=(
            ("alice", PlaylistCollaboratorRole.editor),
            ("bob", PlaylistCollaboratorRole.editor),
            ("diana", PlaylistCollaboratorRole.editor),
            ("hugo", PlaylistCollaboratorRole.viewer),
        ),
        tracks=(
            ("track-01", "alice"),
            ("track-02", "diana"),
            ("track-10", "charlie"),
            ("track-11", "charlie"),
            ("track-15", "diana"),
            ("track-16", "bob"),
            ("track-18", "diana"),
            ("track-27", "alice"),
            ("track-30", "bob"),
            ("track-33", "charlie"),
            ("track-41", "alice"),
            ("track-48", "diana"),
        ),
    ),
)


@dataclass(frozen=True)
class SeedEventSpec:
    title: str
    host_key: str
    visibility: EventVisibility
    license_restriction: EventLicenseRestriction
    invitations: tuple[tuple[str, EventInvitationStatus], ...]
    votes: tuple[tuple[str, str, int], ...]  # (track_id, user_key, vote_value)
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    geo_radius_meters: int | None = None
    start_offset_hours: int | None = None
    end_offset_hours: int | None = None


EVENTS: tuple[SeedEventSpec, ...] = (
    SeedEventSpec(
        title="Friday Rooftop Party",
        host_key="alice",
        visibility=EventVisibility.public,
        license_restriction=EventLicenseRestriction.everyone,
        invitations=(
            ("bob", EventInvitationStatus.accepted),
            ("charlie", EventInvitationStatus.accepted),
            ("diana", EventInvitationStatus.pending),
        ),
        votes=(
            ("track-01", "alice", 1),
            ("track-01", "bob", 1),
            ("track-01", "charlie", 1),
            ("track-01", "diana", 1),
            ("track-02", "alice", 1),
            ("track-02", "diana", 1),
            ("track-02", "ethan", 1),
            ("track-11", "charlie", 1),
            ("track-11", "bob", 1),
            ("track-16", "diana", 1),
            ("track-16", "fiona", 1),
            ("track-20", "bob", 1),
            ("track-20", "hugo", -1),
            ("track-30", "alice", 1),
            ("track-30", "gaetan", 1),
            ("track-48", "diana", 1),
            ("track-50", "charlie", 1),
            ("track-50", "ethan", -1),
        ),
    ),
    SeedEventSpec(
        title="Alice & Bob House Jam",
        host_key="alice",
        visibility=EventVisibility.private,
        license_restriction=EventLicenseRestriction.invited_only,
        invitations=(
            ("bob", EventInvitationStatus.accepted),
            ("charlie", EventInvitationStatus.accepted),
            ("fiona", EventInvitationStatus.pending),
            ("ethan", EventInvitationStatus.declined),
        ),
        votes=(
            ("track-03", "alice", 1),
            ("track-03", "bob", 1),
            ("track-07", "fiona", 1),
            ("track-15", "bob", 1),
            ("track-15", "charlie", 1),
            ("track-24", "bob", 1),
            ("track-26", "alice", 1),
            ("track-35", "charlie", 1),
        ),
    ),
    SeedEventSpec(
        title="Alice Private Listening",
        host_key="alice",
        visibility=EventVisibility.private,
        license_restriction=EventLicenseRestriction.invited_only,
        invitations=(
            ("gaetan", EventInvitationStatus.accepted),
            ("hugo", EventInvitationStatus.accepted),
            ("ines", EventInvitationStatus.pending),
        ),
        votes=(
            ("track-09", "alice", 1),
            ("track-09", "gaetan", 1),
            ("track-28", "gaetan", 1),
            ("track-34", "hugo", 1),
            ("track-36", "ines", 1),
            ("track-44", "alice", 1),
        ),
    ),
    SeedEventSpec(
        title="Bob's Electro Set",
        host_key="bob",
        visibility=EventVisibility.public,
        license_restriction=EventLicenseRestriction.invited_only,
        invitations=(
            ("alice", EventInvitationStatus.accepted),
            ("kenza", EventInvitationStatus.accepted),
            ("lucas", EventInvitationStatus.pending),
        ),
        votes=(
            ("track-18", "bob", 1),
            ("track-18", "alice", 1),
            ("track-21", "bob", 1),
            ("track-31", "lucas", 1),
            ("track-32", "bob", 1),
            ("track-42", "kenza", 1),
            ("track-42", "alice", 1),
        ),
    ),
    SeedEventSpec(
        title="Paris Campus Live",
        host_key="bob",
        visibility=EventVisibility.public,
        license_restriction=EventLicenseRestriction.location_time_restricted,
        latitude=Decimal("48.896600"),
        longitude=Decimal("2.318500"),
        geo_radius_meters=5000,
        start_offset_hours=-2,
        end_offset_hours=24,
        invitations=(
            ("alice", EventInvitationStatus.accepted),
            ("maya", EventInvitationStatus.accepted),
        ),
        votes=(
            ("track-05", "bob", 1),
            ("track-05", "alice", 1),
            ("track-10", "bob", 1),
            ("track-22", "bob", 1),
            ("track-41", "maya", 1),
            ("track-49", "alice", 1),
        ),
    ),
)


async def _reset_database(db: AsyncSession) -> None:
    await db.execute(
        text(
            "TRUNCATE TABLE "
            "event_votes, event_invitations, events, "
            "playlist_tracks, playlist_collaborators, playlists, "
            "tracks, user_music_preferences, friendships, users "
            "RESTART IDENTITY CASCADE"
        )
    )
    await db.commit()


async def _seed_users(db: AsyncSession) -> dict[str, User]:
    hashed_password = hash_password(DEV_PASSWORD)
    users_by_key: dict[str, User] = {}

    for spec in USERS:
        result = await db.execute(select(User).where(User.email == spec.email))
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                email=spec.email,
                password_hash=hashed_password,
                public_name=spec.public_name,
                bio=spec.bio,
                birthdate=spec.birthdate,
                is_email_validated=spec.is_email_validated,
                subscription_type=spec.subscription_type,
                bio_visibility=spec.bio_visibility,
                birthdate_visibility=spec.birthdate_visibility,
                music_preferences_visibility=spec.music_preferences_visibility,
                friends_visibility=spec.friends_visibility,
            )
            db.add(user)
            await db.flush()

        users_by_key[spec.key] = user

        prefs = [
            *(
                {"user_id": user.id, "preference_type": PreferenceType.GENRE, "preference_value": g}
                for g in spec.genres
            ),
            *(
                {
                    "user_id": user.id,
                    "preference_type": PreferenceType.ARTIST,
                    "preference_value": a,
                }
                for a in spec.artists
            ),
        ]
        if prefs:
            await db.execute(
                insert(UserMusicPreference)
                .values(prefs)
                .on_conflict_do_nothing(
                    index_elements=["user_id", "preference_type", "preference_value"]
                )
            )

    await db.commit()
    return users_by_key


async def _seed_friendships(db: AsyncSession, users: dict[str, User]) -> None:
    for sender_key, receiver_key, status in FRIENDSHIPS:
        sender_id = users[sender_key].id
        receiver_id = users[receiver_key].id
        existing = await db.scalar(
            select(Friendship).where(
                or_(
                    (Friendship.user_id == sender_id) & (Friendship.friend_id == receiver_id),
                    (Friendship.user_id == receiver_id) & (Friendship.friend_id == sender_id),
                )
            )
        )
        if existing is None:
            db.add(Friendship(user_id=sender_id, friend_id=receiver_id, status=status))
    await db.commit()


async def _seed_tracks(db: AsyncSession) -> None:
    await db.execute(
        insert(Track).values(list(TRACKS)).on_conflict_do_nothing(index_elements=["id"])
    )
    await db.commit()


async def _seed_playlists(db: AsyncSession, users: dict[str, User]) -> None:
    for spec in PLAYLISTS:
        creator_id = users[spec.creator_key].id
        playlist = await db.scalar(
            select(Playlist).where(
                Playlist.creator_id == creator_id,
                Playlist.title == spec.title,
            )
        )
        if playlist is None:
            playlist = Playlist(
                creator_id=creator_id,
                title=spec.title,
                visibility=spec.visibility,
                license_restriction=spec.license_restriction,
            )
            db.add(playlist)
            await db.flush()

        if spec.collaborators:
            collab_rows = [
                {
                    "playlist_id": playlist.id,
                    "user_id": users[user_key].id,
                    "role": role,
                }
                for user_key, role in spec.collaborators
            ]
            await db.execute(
                insert(PlaylistCollaborator)
                .values(collab_rows)
                .on_conflict_do_nothing(index_elements=["playlist_id", "user_id"])
            )

        if spec.tracks:
            track_rows = [
                {
                    "playlist_id": playlist.id,
                    "track_id": track_id,
                    "position": idx,
                    "added_by": users[added_by_key].id,
                }
                for idx, (track_id, added_by_key) in enumerate(spec.tracks)
            ]
            await db.execute(
                insert(PlaylistTrack)
                .values(track_rows)
                .on_conflict_do_nothing(index_elements=["playlist_id", "track_id"])
            )

    await db.commit()


async def _seed_events(db: AsyncSession, users: dict[str, User]) -> None:
    now = datetime.now(UTC)

    for spec in EVENTS:
        host_id = users[spec.host_key].id
        event = await db.scalar(
            select(Event).where(
                Event.host_id == host_id,
                Event.title == spec.title,
            )
        )
        if event is None:
            start_time = (
                now + timedelta(hours=spec.start_offset_hours)
                if spec.start_offset_hours is not None
                else None
            )
            end_time = (
                now + timedelta(hours=spec.end_offset_hours)
                if spec.end_offset_hours is not None
                else None
            )
            event = Event(
                host_id=host_id,
                title=spec.title,
                visibility=spec.visibility,
                license_restriction=spec.license_restriction,
                latitude=spec.latitude,
                longitude=spec.longitude,
                geo_radius_meters=spec.geo_radius_meters,
                start_time=start_time,
                end_time=end_time,
            )
            db.add(event)
            await db.flush()

        if spec.invitations:
            invite_rows = [
                {
                    "event_id": event.id,
                    "user_id": users[user_key].id,
                    "status": status,
                }
                for user_key, status in spec.invitations
            ]
            await db.execute(
                insert(EventInvitation)
                .values(invite_rows)
                .on_conflict_do_nothing(index_elements=["event_id", "user_id"])
            )

        if spec.votes:
            vote_rows = [
                {
                    "event_id": event.id,
                    "track_id": track_id,
                    "user_id": users[user_key].id,
                    "vote_value": vote_value,
                }
                for track_id, user_key, vote_value in spec.votes
            ]
            await db.execute(
                insert(EventVote)
                .values(vote_rows)
                .on_conflict_do_nothing(index_elements=["event_id", "track_id", "user_id"])
            )

    await db.commit()


async def seed_database(*, reset: bool = False) -> None:
    """Populate the database with realistic development test data."""
    async with SessionLocal() as db:
        if reset:
            await _reset_database(db)
        users = await _seed_users(db)
        await _seed_friendships(db, users)
        # await _seed_tracks(db)
        # await _seed_playlists(db, users)
        # await _seed_events(db, users)

    # print(
    #     f"Seeded {len(USERS)} users, {len(TRACKS)} tracks, "
    #     f"{len(PLAYLISTS)} playlists, {len(EVENTS)} events."
    # )
    print(f"Main test accounts (password: {DEV_PASSWORD}):")
    print("  - alice@musicroom.dev (paid, validated)")
    print("  - bob@musicroom.dev   (free, validated)")
    print("  - charlie@musicroom.dev, diana@musicroom.dev, ... (sam & tara unverified)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the Music Room database.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Truncate existing data before seeding.",
    )
    args = parser.parse_args()
    asyncio.run(seed_database(reset=args.reset))


if __name__ == "__main__":
    main()
