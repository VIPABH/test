from datetime import datetime

from telethon import events
from telethon.tl import types
from telethon.tl.functions.channels import LeaveChannelRequest

from Resources import *  # hint, ment (async)
from ABH import ABH


# ───────────────────────── أدوات مساعدة ─────────────────────────

_my_id = None


async def my_id():
    """يجلب id البوت مرة وحدة ويخزنه."""
    global _my_id
    if _my_id is None:
        _my_id = (await ABH.get_me()).id
    return _my_id


async def channel_mention(update):
    entity = await ABH.get_entity(types.PeerChannel(update.channel_id))
    title = entity.title
    if getattr(entity, "username", None):
        url = f"https://t.me/{entity.username}"
    else:
        url = f"https://t.me/c/{update.channel_id}/1"
    return f"[{title}]({url})"


async def actor_mention(update):
    actor_id = getattr(update, "actor_id", None)
    if not actor_id:
        return "غير معروف"
    try:
        return await ment(actor_id)
    except Exception:
        return f"`{actor_id}`"


def fmt_time(update):
    date = getattr(update, "date", None) or datetime.now()
    return date.strftime("%Y-%m-%d %H:%M")


async def build_info(update, title, with_actor=True):
    text = (
        f"{title}\n"
        f"المجموعة: ( {await channel_mention(update)} )\n"
        f"ايديها: ( `{update.channel_id}` )\n"
    )
    if with_actor:
        text += (
            f"بواسطة: ( {await actor_mention(update)} )\n"
            f"ايديه: ( `{getattr(update, 'actor_id', 0)}` )\n"
        )
    text += f"الوقت: ( {fmt_time(update)} )"
    return text


async def say_and_leave(channel_id, message):
    peer = types.PeerChannel(channel_id)
    try:
        await ABH.send_message(peer, message)
    except Exception:
        pass  # ممكن ما اكدر ارسل (مقيّد/محظور)
    try:
        await ABH(LeaveChannelRequest(await ABH.get_input_entity(peer)))
    except Exception:
        pass


def status_of(p):
    if p is None:
        return "left"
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


# ───────────────────────── الترجمات ─────────────────────────

rights_translation = {
    "change_info": "تغيير معلومات المجموعة",
    "ban_users": "حظر الأعضاء",
    "invite_users": "دعوة أعضاء",
    "pin_messages": "تثبيت الرسائل",
    "add_admins": "إضافة مشرفين",
    "manage_call": "إدارة المكالمات الصوتية",
    "anonymous": "الوضع المتخفي",
    "delete_messages": "حذف الرسائل",
    "manage_topics": "إدارة المواضيع",
    "manage_ranks": "تغيير الالقاب",
}

PERMISSIONS_AR = {
    "send_messages": "إرسال الرسائل",
    "send_plain": "إرسال النصوص",
    "send_media": "إرسال الوسائط",
    "send_photos": "إرسال الصور",
    "send_videos": "إرسال الفيديوهات",
    "send_roundvideos": "إرسال رسائل الفيديو (الدائرية)",
    "send_audios": "إرسال الملفات الصوتية",
    "send_voices": "إرسال البصمات الصوتية",
    "send_docs": "إرسال الملفات والمستندات",
    "send_stickers": "إرسال الملصقات",
    "send_gifs": "إرسال الصور المتحركة (GIF)",
    "send_games": "إرسال الألعاب",
    "send_inline": "استخدام البوتات المضمنة (Inline)",
    "send_polls": "إنشاء الاستفتاءات",
    "send_reactions": "إضافة التفاعلات",
    "embed_links": "معاينة الروابط",
    "invite_users": "إضافة الأعضاء",
    "pin_messages": "تثبيت الرسائل",
    "change_info": "تغيير معلومات المجموعة",
    "manage_topics": "إدارة المواضيع",
    "edit_rank": "تعديل الألقاب",
    "view_messages": "قراءة الرسائل (حظر من المجموعة)",
}


def tr_admin(right):
    return rights_translation.get(right, right)


def tr_perm(right):
    return PERMISSIONS_AR.get(right, right)


# ───────────────────────── المعالج ─────────────────────────

@ABH.on(events.Raw(types.UpdateChannelParticipant))
async def on_channel_participant(update):
    if update.user_id != await my_id():
        return

    old = status_of(update.prev_participant)
    new = status_of(update.new_participant)
    gone = ("left", "banned")

    # البوت انحظر
    if new == "banned":
        if old == "banned":
            return
        return await hint(await build_info(update, "تم حظر البوت"))

    # البوت غادر
    if new == "left" and old not in gone:
        return await hint(await build_info(update, "غادرت من المجموعة", with_actor=False))

    # البوت انضاف للمجموعة
    if old in gone and new not in gone:
        if new == "admin":
            await ABH.send_message(
                types.PeerChannel(update.channel_id),
                f"البوت شغال شكرا ( {await actor_mention(update)} )",
            )
            return await hint(await build_info(update, "ضافوني للمجموعه كمشرف"))
        await say_and_leave(
            update.channel_id,
            f"عذرا عزيزي ( {await actor_mention(update)} ) \n احتاج ان اكون مشرف حته ابقه وياكم🌚",
        )
        return

    # عضو/مقيّد ← مشرف
    if old in ("member", "restricted") and new == "admin":
        return await hint(await build_info(update, "رفعوني بالمجموعة"))

    # تغيير القيود (مقيّد)
    if "restricted" in (old, new):
        before = banned_rights(update.prev_participant)
        after = banned_rights(update.new_participant)
        added, removed = after - before, before - after

        if added:
            text = await build_info(update, "غيروا صلاحياتي (قيود جديدة)")
            text += "\nالقيود المضافة:\n" + "\n".join(f"🚫 {tr_perm(r)}" for r in added)
            await hint(text)
            # إذا منعوني من الإرسال، ما أكدر أحجي، أطلع بصمت
            if "send_messages" in added:
                await say_and_leave(update.channel_id, "")
            return

        if removed:
            text = await build_info(update, "غيروا صلاحياتي (إزالة قيود)")
            text += "\nالقيود المزالة:\n" + "\n".join(f"✅ {tr_perm(r)}" for r in removed)
            return await hint(text)
        return

    # نزلوني من الإشراف
    if old == "admin" and new in ("member", "restricted"):
        await hint(await build_info(update, "نزلوني من المجموعة"))
        await say_and_leave(update.channel_id, "وداعا😁")
        return

    # تعديل صلاحيات الإشراف
    if old == "admin" and new == "admin":
        before = admin_rights(update.prev_participant)
        after = admin_rights(update.new_participant)
        gained, lost = after - before, before - after
        if not gained and not lost:
            return

        text = await build_info(update, "عدلوا صلاحياتي")
        if gained:
            text += "\n\nالصلاحيات المضافة:\n" + "\n".join(
                f"👍🏾 {tr_admin(r)}" for r in gained
            )
        if lost:
            text += "\n\nالصلاحيات المحذوفة:\n" + "\n".join(
                f"👎 {tr_admin(r)}" for r in lost
            )
        return await hint(text)
