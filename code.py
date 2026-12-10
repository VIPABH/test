import logging

from telethon import events
from telethon.tl import types

from ABH import ABH  # الكيان (العميل) من ملف ABH

# ====== الإعدادات ======
OWNER_ID = 1910015590   # المستلم للتنبيهات
TARGET_ID = None        # None = مراقبة الحساب/البوت الذي يشغّل ABH، أو ضع آيدي بوت آخر
# =======================

log = logging.getLogger("bot_monitor")
ME = None


async def is_target(user_id):
    global ME
    if TARGET_ID:
        return user_id == TARGET_ID
    if ME is None:
        ME = await ABH.get_me()
    return user_id == ME.id


def status_of(p):
    """يحوّل حالة العضوية إلى كلمة بسيطة."""
    if p is None:
        return "none"
    if isinstance(p, types.ChannelParticipantCreator):
        return "creator"
    if isinstance(p, types.ChannelParticipantAdmin):
        return "admin"
    if isinstance(p, types.ChannelParticipantBanned):
        if p.banned_rights.view_messages:
            return "banned"
        return "left" if p.left else "restricted"
    if isinstance(p, types.ChannelParticipantLeft):
        return "left"
    return "member"


def admin_rights(p):
    r = getattr(p, "admin_rights", None)
    return {k for k, v in r.to_dict().items() if v is True} if r else set()


def banned_rights(p):
    r = getattr(p, "banned_rights", None)
    return {k for k, v in r.to_dict().items() if v is True} if r else set()


async def chat_name(peer):
    try:
        ent = await ABH.get_entity(peer)
        return f"{getattr(ent, 'title', '')} ({ent.id})"
    except Exception:
        return f"ID {getattr(peer, 'channel_id', None) or getattr(peer, 'chat_id', '?')}"


async def notify(text):
    log.info(text.replace("\n", " | "))
    try:
        await ABH.send_message(OWNER_ID, text)
    except Exception as e:
        log.warning("تعذر إرسال التنبيه: %s", e)


# ---------- المجموعات الخارقة (supergroups) والقنوات ----------
@ABH.on(events.Raw(types.UpdateChannelParticipant))
async def on_channel_participant(update):
    if not await is_target(update.user_id):
        return

    old = status_of(update.prev_participant)
    new = status_of(update.new_participant)
    gone = ("none", "left", "banned")
    text = None

    if new == "banned":
        text = "🚫 تم حظر/طرد البوت"
    elif new in ("left", "none") and old not in gone:
        text = "🚪 البوت خرج أو أُزيل من الدردشة"
    elif old in gone and new not in gone:
        text = "✅ تمت إضافة البوت" + (" كمشرف" if new == "admin" else "")
    elif old in ("member", "restricted") and new == "admin":
        text = "⬆️ تمت ترقية البوت إلى مشرف"
    elif old == "admin" and new in ("member", "restricted"):
        text = "⬇️ تم سحب الإشراف من البوت بالكامل"
    elif old == "admin" and new == "admin":
        before = admin_rights(update.prev_participant)
        after = admin_rights(update.new_participant)
        lost, gained = before - after, after - before
        if lost:
            text = "⚠️ نقصت صلاحيات البوت:\n- " + "\n- ".join(sorted(lost))
        elif gained:
            text = "➕ زادت صلاحيات البوت:\n+ " + "\n+ ".join(sorted(gained))
    elif "restricted" in (old, new):
        before = banned_rights(update.prev_participant)
        after = banned_rights(update.new_participant)
        added, removed = after - before, before - after
        if added:
            text = "⚠️ تم تقييد البوت:\n- " + "\n- ".join(sorted(added))
        elif removed:
            text = "✔️ رُفع بعض القيود عن البوت:\n+ " + "\n+ ".join(sorted(removed))

    if text:
        name = await chat_name(types.PeerChannel(update.channel_id))
        actor = f"\nبواسطة: {update.actor_id}" if update.actor_id else ""
        await notify(f"{text}\nالدردشة: {name}{actor}")


# ---------- المجموعات العادية (القديمة الصغيرة) ----------
@ABH.on(events.Raw((
    types.UpdateChatParticipantAdd,
    types.UpdateChatParticipantDelete,
    types.UpdateChatParticipantAdmin,
)))
async def on_chat_participant(update):
    if not await is_target(update.user_id):
        return

    if isinstance(update, types.UpdateChatParticipantAdd):
        text = "✅ تمت إضافة البوت"
    elif isinstance(update, types.UpdateChatParticipantDelete):
        text = "🚪 تم إخراج البوت"
    elif update.is_admin:
        text = "⬆️ تمت ترقية البوت إلى مشرف"
    else:
        text = "⬇️ تم سحب الإشراف من البوت"

    name = await chat_name(types.PeerChat(update.chat_id))
    await notify(f"{text}\nالدردشة: {name}")
