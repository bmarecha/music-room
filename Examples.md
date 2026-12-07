# Database Seed Examples & Test Guide

Run `make seed` (or `make seed-reset` to wipe and recreate) to populate the database.

---

## Main Test Accounts

All seeded accounts share the password **`Password123!`**.

| Account | Email | Subscription | Email Validated | Notes |
|---|---|---|---|---|
| **Alice** | `alice@musicroom.dev` | `paid` | Yes | Main host/creator, 9 accepted friends, 2 pending invites |
| **Bob** | `bob@musicroom.dev` | `free` | Yes | Main collaborator/invitee, 9 accepted friends, 2 pending invites |
| **Charlie** | `charlie@musicroom.dev` | `paid` | Yes | Friend of both Alice & Bob |
| **Fiona** | `fiona@musicroom.dev` | `paid` | Yes | Friend of Alice & Bob (Profile visibility example: friend) |
| **Paul** | `paul@musicroom.dev` | `free` | Yes | Sent pending friend invite to Alice (Profile visibility example: non-friend) |
| **Olivia** | `olivia@musicroom.dev` | `free` | Yes | Received pending friend invite from Alice (`bio` is `private`) |
| **Sam / Tara** | `sam@musicroom.dev` / `tara@musicroom.dev` | `free` | **No** | Unverified email accounts |

---

## Profile Visibility Walkthrough (From Alice's Profile)

### 1. Fiona (`fiona@musicroom.dev`) — **Accepted Friend**
| Section | Visibility | Visible to Alice? |
|---|---|---|---|
| **Music Preferences** | `public` | **Yes** (public) |
| **Bio** | `friends` | **Yes** (Alice is Fiona's friend) |
| **Friends** | `friends` | **Yes** (Alice is Fiona's friend) |
| **Birthdate** | `private` | **No** (always hidden except to Fiona) |

### 2. Paul (`paul@musicroom.dev`) — **Not a Friend Yet (Pending Invite)**
| Section | Visibility | Visible Before Accepting? | Visible After Accepting? |
|---|---|---|---|---|
| **Music Preferences** | `public` | **Yes** (public) | **Yes** |
| **Bio** | `friends` | **No** (hidden to non-friends) | **Yes** (unlocked!) |
| **Friends** | `friends` | **No** (`Aucun ami visible`) | **Yes** (unlocked!) |
| **Birthdate** | `private` | **No** (private) | **No** (still private) |

> **Tip:** To re-test Paul in the "non-friend" state after accepting his invite, run `make seed-reset`.

---

## Seeded Playlists (7)

| Playlist | Creator | Visibility | Edit License | Alice's Access | Bob's Access |
|---|---|---|---|---|---|
| **Road Trip Classics** | Alice | `public` | `everyone_edit` | Creator | `editor` |
| **Studio Late Night** | Alice | `private` | `invited_only_edit` | Creator | `editor` (Ethan is `viewer`) |
| **Alice Indie Vault** | Alice | `private` | `invited_only_edit` | Creator | **No access** |
| **Bob Workout Mix** | Bob | `public` | `everyone_edit` | Can view & edit (public) | Creator |
| **Bob Secret Beats** | Bob | `private` | `invited_only_edit` | `viewer` (read-only) | Creator |
| **Bob & Crew Hip-Hop** | Bob | `private` | `invited_only_edit` | **No access** | Creator |
| **Community Top Picks** | Charlie | `public` | `everyone_edit` | `editor` | `editor` |

---

## Seeded Events (5)

| Event | Host | Visibility | Vote License | Notes |
|---|---|---|---|---|
| **Friday Rooftop Party** | Alice | `public` | `everyone` | Open to all users; 18 seeded votes |
| **Alice & Bob House Jam** | Alice | `private` | `invited_only` | Bob & Charlie `accepted`, Fiona `pending`, Ethan `declined` |
| **Alice Private Listening** | Alice | `private` | `invited_only` | Bob is **not** invited (hidden from Bob) |
| **Bob's Electro Set** | Bob | `public` | `invited_only` | Visible to everyone, only invited users (e.g. Alice, Kenza, Lucas) can vote |
| **Paris Campus Live** | Bob | `public` | `location_time_restricted` | Center `48.896600, 2.318500`, `5000`m radius, active `now - 2h` to `now + 24h` |
