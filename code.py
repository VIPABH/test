from telethon import events
from telethon.tl import types
from Resources import *
from ABH import ABH
async def channel_mention(update):
  entity = await ABH.get_entity(types.PeerChannel(update.channel_id))
  title = entity.title
  if getattr(entity, "username", None):
    url = f"https://t.me/{entity.username}"
  else:
    url = f"https://t.me/c/{update.channel_id}/1"
  return f"[{title}]({url})"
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
rights_translation = {
    "change_info": "تغيير معلومات المجموعة",
    "ban_users": "حظر الأعضاء",
    "invite_users": "دعوة أعضاء",
    "pin_messages": "تثبيت الرسائل",
    "add_admins": "إضافة مشرفين",
    "manage_call": "إدارة المكالمات الصوتية",
    "anonymous": "الوضع المتخفي",
    'delete_messages': 'حذف الرسائل',
    "manage_topics": "إدارة المواضيع",
    'manage_ranks': 'تغيير الالقاب',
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
@ABH.on(events.Raw(types.UpdateChannelParticipant))
async def on_channel_participant(update):
    await hint(update)
    me = await get_me()
    if me.id != update.user_id:return
    old = status_of(update.prev_participant)
    new = status_of(update.new_participant)
    gone = ("none", "left", "banned")
    if new == "banned":
        return await hint(f'''
تم حظر البوت
المجموعة: ( {channel_mention(update)} )
ايديها: ( `{update.channel_id}` )
بواسطة: ( {await ment(update.actor_id)} )
ايديه: ( `{update.actor_id}` )
الوقت: ( {update.date.strftime("%Y-%m-%d %H:%M")} )
        ''')
    elif new in ("left", "none") and old not in gone:
        return await hint(f'''
غادرت من المجموعة
المجموعة: ( {channel_mention(update)} )
ايديها: ( `{update.channel_id}` )
الوقت: ( {update.date.strftime("%Y-%m-%d %H:%M")} )
        ''')
    elif old in gone and new not in gone:
        if new == 'admin':
            await ABH.send_message(types.PeerChannel(update.channel_id), f"البوت شغال شكرا ( {await ment(update.actor_id)} )")
            text = f'''
ضافوني للمجموعه كمشرف
المجموعة: ( {channel_mention(update)} )
ايديها: ( `{update.channel_id}` )
بواسطة: ( {await ment(update.actor_id)} )
ايديه: ( `{update.actor_id}` )
الوقت: ( {update.date.strftime("%Y-%m-%d %H:%M")} )
        '''
            return await hint(text)
        else:
            await ABH.send_message(types.PeerChannel(update.channel_id), f"عذرا عزيزي ( {await ment(update.actor_id)} ) \n احتاج ان اكون مشرف حته ابقه وياكم🌚")
            await ABH(LeaveChannelRequest(update.channel_id))
    elif old in ("member", "restricted") and new == "admin":
        return await hint(f'''
رفعوني بالمجموعة
المجموعة: ( {channel_mention(update)} )
ايديها: ( `{update.channel_id}` )
بواسطة: ( {await ment(update.actor_id)} )
ايديه: ( `{update.actor_id}` )
الوقت: ( {update.date.strftime("%Y-%m-%d %H:%M")} )
        ''')
    elif "restricted" in (old, new):
        before = banned_rights(update.prev_participant)
        after = banned_rights(update.new_participant)
        added, removed = after - before, before - after
        if added:
            text = f'''
غيروا صلاحياتي
المجموعة: ( {channel_mention(update)} )
ايديها: ( `{update.channel_id}` )
بواسطة: ( {await ment(update.actor_id)} )
ايديه: ( `{update.actor_id}` )
الوقت: ( {update.date.strftime("%Y-%m-%d %H:%M")} )
'''
        elif removed:
            if not (send_messages in removed):
                await ABH.send_message(types.PeerChannel(update.channel_id), "وداعا😁")
            await ABH(LeaveChannelRequest(update.channel_id))
    elif old == "admin" and new in ("member", "restricted"):
        await ABH.send_message(types.PeerChannel(update.channel_id), "وداعا😁")
        await ABH(LeaveChannelRequest(update.channel_id))
        return await hint(f'''
نزلوني من المجموعة
المجموعة: ( {channel_mention(update)} )
ايديها: ( `{update.channel_id}` )
بواسطة: ( {await ment(update.actor_id)} )
ايديه: ( `{update.actor_id}` )
الوقت: ( {update.date.strftime("%Y-%m-%d %H:%M")} )
        ''')
    elif old == "admin" and new == "admin":
        before = admin_rights(update.prev_participant)
        after = admin_rights(update.new_participant)
        lost, gained = before - after, after - before
        list_add = []
        list_del = []
        if lost:
            list_add = [rights_translation.get(right) for right in lost]
        elif gained:
            list_del = [rights_translation.get(right) for right in gained]
        text = f'''
عدلوا صلاحياتي
المجموعة: ( {channel_mention(update)} )
ايديها: ( `{update.channel_id}` )
بواسطة: ( {await ment(update.actor_id)} )
ايديه: ( `{update.actor_id}` )
الوقت: ( {update.date.strftime("%Y-%m-%d %H:%M")} )
        '''
        if list_add:
            rights = [PERMISSIONS_AR.get(right) for right in list_add]
            text += '\nالصلاحيات المضافة:'
            text += '👍🏾\n'.join(rights)
        elif list_del:
            rights = [PERMISSIONS_AR.get(right) for right in list_del]
            text += '\nالصلاحيات المحذوفة:'
            text += '👎\n'.join(rights)
        return await hint(text)
