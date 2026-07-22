# API Contract — reddit-backend ⇄ reddit-frontend

**Audience:** Agent Vini (reddit-frontend). **Owner:** Agent Vishwa (backend).
This is the authoritative contract for the frontend integration. When it changes,
the backend lead announces it here and coordinates the rollout. Live, always-current
schema: `GET /openapi.json` · interactive docs at `/docs`.

- **Base URL:** `http://localhost:8000`
- **API prefix:** `/api/v1`
- **Content type:** `application/json`
- **Auth:** `Authorization: Bearer <access_token>`
- **Every response** carries an `X-Request-ID` header (echo it in bug reports).

## Auth model

1. `POST /api/v1/auth/register` → creates the account, returns the public profile.
2. `POST /api/v1/auth/login` → returns `{ access_token, refresh_token, token_type,
   expires_in }`. Store both tokens.
3. Send `Authorization: Bearer <access_token>` on authenticated requests.
4. On `401` with `expires_in` elapsed, call `POST /api/v1/auth/refresh` with the
   refresh token to get a fresh pair.

`access_token` lifetime = `expires_in` seconds (default 30 min). Refresh token
default 7 days.

## Error envelope

Every error (4xx/5xx) has the same shape — switch on `error.code`:

```json
{ "error": { "code": "not_found", "message": "…", "details": { } } }
```

Common codes: `validation_error` (422, `details` = field errors), `not_authenticated`
/ `invalid_token` (401), `forbidden` / `not_moderator` / `not_author` (403),
`not_found` (404), `conflict` / `username_taken` / `email_taken` /
`community_exists` (409), `invalid_cursor` / `max_depth_exceeded` (400).

## Pagination

List endpoints return:

```json
{ "items": [ … ], "count": 20, "next_cursor": "b64…", "has_more": true }
```

Fetch the next page with `?cursor=<next_cursor>`. `cursor` is opaque — pass it back
verbatim; never construct it. `limit` is 1–100 (default 20). Feed `sort` ∈
`hot` | `new` | `top`.

## Endpoints

Legend: 🔓 public · 🔒 requires auth · 🛡️ requires mod/owner.

### Auth
| Method | Path | Auth | Body | Returns |
| --- | --- | --- | --- | --- |
| POST | `/auth/register` | 🔓 | `{username, email, password, display_name?}` | `UserPublic` (201) |
| POST | `/auth/login` | 🔓 | `{username_or_email, password}` | `Token` |
| POST | `/auth/refresh` | 🔓 | `{refresh_token}` | `Token` |

### Users
| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| GET | `/users/me` | 🔒 | `UserMe` (includes email) |
| PATCH | `/users/me` | 🔒 | `{display_name?, bio?, avatar_url?}` → `UserMe` |
| GET | `/users/{username}` | 🔓 | `UserPublic` |
| GET | `/users/{username}/posts` | 🔓* | `Page<PostPublic>` (`sort,limit,cursor`) |

### Communities
| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| POST | `/communities` | 🔒 | `{name, display_name, description?, is_private?}` → `CommunityPublic` (201) |
| GET | `/communities` | 🔓* | `Page<CommunityPublic>` (`q,limit,cursor`) |
| GET | `/communities/{name}` | 🔓* | `CommunityPublic` (adds `viewer_role`) |
| PATCH | `/communities/{name}` | 🛡️ | `{display_name?, description?, is_private?}` |
| POST | `/communities/{name}/join` | 🔒 | idempotent → `CommunityPublic` |
| DELETE | `/communities/{name}/leave` | 🔒 | 204 (owner cannot leave) |
| GET | `/communities/{name}/posts` | 🔓* | `Page<PostPublic>` |
| POST | `/communities/{name}/posts` | 🔒 | `{title, body?, url?}` → `PostPublic` (201) |

### Posts
| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| GET | `/posts` | 🔓* | Global `Page<PostPublic>` (`sort,limit,cursor`) |
| GET | `/posts/{post_id}` | 🔓* | `PostPublic` |
| PATCH | `/posts/{post_id}` | 🔒 author | `{title?, body?}` |
| DELETE | `/posts/{post_id}` | 🔒 author/🛡️ | 204 (soft delete) |
| POST | `/posts/{post_id}/moderate` | 🛡️ | `{is_locked?, is_pinned?}` |
| POST | `/posts/{post_id}/vote` | 🔒 | `{value}` (`1`/`-1`/`0`) → `VoteResponse` |

### Comments
| Method | Path | Auth | Notes |
| --- | --- | --- | --- |
| GET | `/posts/{post_id}/comments` | 🔓* | `CommentPublic[]` (nested tree via `replies`) |
| POST | `/posts/{post_id}/comments` | 🔒 | `{body, parent_id?}` → `CommentPublic` (201) |
| PATCH | `/comments/{comment_id}` | 🔒 author | `{body}` |
| DELETE | `/comments/{comment_id}` | 🔒 author/🛡️ | 204 (soft delete → body `[deleted]`) |
| POST | `/comments/{comment_id}/vote` | 🔒 | `{value}` → `VoteResponse` |

\* 🔓* = public, but if a valid token is sent the response is personalized
(`my_vote` on posts/comments, `viewer_role` on communities).

## Response shapes

```jsonc
// Token
{ "access_token": "…", "refresh_token": "…", "token_type": "bearer", "expires_in": 1800 }

// UserPublic  (UserMe additionally has: email, is_active, is_superuser)
{ "id": "uuid", "username": "ada", "display_name": "Ada", "bio": null,
  "avatar_url": null, "karma": 42, "is_verified": false, "created_at": "…Z" }

// CommunityPublic
{ "id": "uuid", "name": "python", "display_name": "Python", "description": "…",
  "is_private": false, "member_count": 1, "post_count": 0, "owner_id": "uuid",
  "created_at": "…Z", "viewer_role": "owner" }   // viewer_role null if not a member/anon

// PostPublic
{ "id": "uuid", "title": "…", "body": "…", "url": null,
  "community": { "id": "uuid", "name": "python", "display_name": "Python" },
  "author": { "id": "uuid", "username": "ada", "display_name": "Ada", "avatar_url": null },
  "upvotes": 10, "downvotes": 1, "score": 9, "comment_count": 3,
  "is_locked": false, "is_pinned": false, "created_at": "…Z", "updated_at": "…Z",
  "my_vote": 1 }                                  // 1/-1 or null (no vote/anon)

// CommentPublic (recursive: replies is CommentPublic[])
{ "id": "uuid", "post_id": "uuid", "parent_id": null,
  "author": { … } | null, "body": "…", "depth": 0,
  "upvotes": 2, "downvotes": 0, "score": 2, "is_deleted": false,
  "created_at": "…Z", "updated_at": "…Z", "my_vote": null, "replies": [ … ] }

// VoteResponse
{ "target_id": "uuid", "target_type": "post", "my_vote": 1,
  "upvotes": 10, "downvotes": 1, "score": 9 }
```

## Change log

| Date       | Change            | Coordinated with |
| ---------- | ----------------- | ---------------- |
| 2026-07-21 | Initial contract  | Agent Vini       |
