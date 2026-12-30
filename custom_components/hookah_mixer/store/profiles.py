"""Guests, bowls, recipe templates, the travel bag and small settings."""

from __future__ import annotations

from typing import Any
import uuid

from ..engine import Template, clean_wishes, parse_template
from .common import MAX_GUESTS, MAX_HEAD_COUNT, MAX_HEAD_NAME, MAX_HEADS, MAX_TEMPLATES


class ProfileStore:
    """What the user set up."""

    def set_tips(self, device: str, offset: int) -> None:
        """What you heat with, for the tips at a mix."""
        self.tips = self._clean_tips({"device": device, "offset": offset})
        self._save(notify=False, shelf=False)

    def set_bag(self, bowls: dict[str, int], bowl_g: float | None) -> None:
        """Remember what is planned for the trip (only for mixes that are saved)."""
        self.bag = self._clean_bag({"bowls": {k: n for k, n in bowls.items() if k in self.mixes}, "bowl_g": bowl_g})
        self._save(notify=False, shelf=False)

    def set_todo_list(self, entity_id: str) -> None:
        """The to-do list that takes the shopping when Larder does not."""
        self.todo_list = entity_id
        self._save(notify=False, shelf=False)

    def set_ai(self, entity_id: str) -> None:
        """The AI Task entity that may be asked; empty for none."""
        self.ai_entity = entity_id
        self._save(notify=False, shelf=False)

    def set_mixer_view(self, view: str) -> None:
        """How the panel draws a mix: with smoke or as a bowl."""
        self.mixer_view = view
        self._save(notify=False, shelf=False)

    # ---- unwanted flavours and guests ----
    def set_avoid(self, wishes: list[str]) -> list[str]:
        """The flavours that must never be in a mix."""
        self.avoid = list(clean_wishes(wishes))
        self._save(shelf=False)
        return self.avoid

    def save_guest(self, guest_id: str | None, name: str, likes: list[str], dislikes: list[str]) -> dict[str, Any]:
        """Add or change a guest; ``ValueError`` without a name, for a name twice or when there are too many."""
        known = [g["id"] for g in self.guests]
        if guest_id is not None and guest_id not in known:
            raise ValueError("Unknown guest")
        if guest_id is None and len(known) >= MAX_GUESTS:
            raise ValueError("Too many guests")
        gid = guest_id or uuid.uuid4().hex[:8]
        cleaned = self._clean_guests([{"id": gid, "name": name, "likes": likes, "dislikes": dislikes}])
        if not cleaned:
            raise ValueError("A guest needs a name")
        if any(g["name"].casefold() == cleaned[0]["name"].casefold() and g["id"] != gid for g in self.guests):
            raise ValueError("The name is already used")
        if guest_id is None:
            self.guests.append(cleaned[0])
        else:
            self.guests[known.index(gid)] = cleaned[0]
        self._save(notify=False, shelf=False)
        return cleaned[0]

    def delete_guest(self, guest_id: str) -> bool:
        """Remove a guest."""
        kept = [g for g in self.guests if g["id"] != guest_id]
        if len(kept) == len(self.guests):
            return False
        self.guests = kept
        self._save(notify=False, shelf=False)
        return True

    def own_templates(self) -> list[Template]:
        """The own templates for the mixer."""
        found = (parse_template(t["id"], t["direction"], t["slots"]) for t in self.templates)
        return [t for t in found if t is not None]

    def save_template(self, template_id: str | None, name: str, direction: str, slots: list[Any]) -> dict[str, Any]:
        """Add or change an own template; ``ValueError`` if it cannot work or there are too many."""
        known = [t["id"] for t in self.templates]
        if template_id is not None and template_id not in known:
            raise ValueError("Unknown template")
        if template_id is None and len(known) >= MAX_TEMPLATES:
            raise ValueError("Too many templates")
        tid = template_id or f"own-{uuid.uuid4().hex[:8]}"
        cleaned = self._clean_templates([{"id": tid, "name": name, "direction": direction, "slots": slots}])
        if not cleaned:
            raise ValueError("The template is not complete")
        if any(t["name"].casefold() == cleaned[0]["name"].casefold() and t["id"] != tid for t in self.templates):
            raise ValueError("The name is already used")
        if template_id is None:
            self.templates.append(cleaned[0])
        else:
            self.templates[known.index(tid)] = cleaned[0]
        self._save(shelf=False)
        return cleaned[0]

    def delete_template(self, template_id: str) -> bool:
        """Remove an own template."""
        kept = [t for t in self.templates if t["id"] != template_id]
        if len(kept) == len(self.templates):
            return False
        self.templates = kept
        self._save(shelf=False)
        return True

    def save_head(
        self, head_id: str | None, name: str, grams: float, count: int, default: bool
    ) -> dict[str, Any] | None:
        """Add or change a head profile; None when the list is full."""
        entry = {
            "id": head_id or uuid.uuid4().hex[:8],
            "name": " ".join(name.split())[:MAX_HEAD_NAME],
            "grams": round(float(grams), 1),
            "count": max(1, min(MAX_HEAD_COUNT, int(count))),
            "default": default,
        }
        for i, h in enumerate(self.heads):
            if h["id"] == entry["id"]:
                self.heads[i] = entry
                break
        else:
            if len(self.heads) >= MAX_HEADS:
                return None
            self.heads.append(entry)
        if default:
            for h in self.heads:
                h["default"] = h["id"] == entry["id"]
        self.heads = self._clean_heads(self.heads)
        self._save(shelf=False)
        return next(h for h in self.heads if h["id"] == entry["id"])

    def delete_head(self, head_id: str) -> bool:
        """Remove a head profile."""
        kept = [h for h in self.heads if h["id"] != head_id]
        if len(kept) == len(self.heads):
            return False
        self.heads = self._clean_heads(kept)
        self._save(shelf=False)
        return True
