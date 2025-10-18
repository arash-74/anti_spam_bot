from telegram.ext import ApplicationBuilder,ContextTypes,CommandHandler,MessageHandler,filters,CallbackQueryHandler
from telegram import Update,InlineKeyboardButton,InlineKeyboardMarkup,ChatPermissions
from time import time
from datetime import timedelta
async def show_law(context:ContextTypes.DEFAULT_TYPE):
    law = 'قوانین ...'
    await context.bot.send_message(context.job.data['chat_id'],law)
async def intro_handler(update:Update,context:ContextTypes.DEFAULT_TYPE):
    active = context.chat_data.get('active',False)
    job = context.job_queue
    if active:
        text = 'ربات ضد اسپم فعال است'
    else:
        text = 'ربات ضد اسپم فعال شد'
        context.chat_data['active'] = True
        job.run_repeating(interval=timedelta(days=1),
                          chat_id=update.message.chat.id,
                          name='قوانین',
                          callback=show_law,
                          data={'chat_id':update.message.chat_id}
                          )

    await update.message.reply_text(text)

async def anti_spam_message(update:Update,context:ContextTypes.DEFAULT_TYPE):
    msg = update.message
    chat_id = msg.chat_id
    user_id = msg.from_user.id
    
    user_role = await context.bot.get_chat_member(chat_id,user_id)
    if user_role.status not in ['owner','admin','creator'] and context.chat_data.get('active',False):
        ########## url ##########
        for entity in msg.entities:
            if entity.type == 'url':
                await context.bot.restrict_chat_member(
                    chat_id,user_id,ChatPermissions(can_send_messages=False))
                mention = msg.from_user.mention_html()
                await msg.delete()
                await context.bot.send_message(chat_id,f'کاربر {mention} مسدود شد',parse_mode='HTML')
        ########## chat limit ##########
        now = time()
        users_chat = context.chat_data.setdefault(str(user_id),{})
        users_chat['username'] = update.message.from_user.username
        chats = users_chat.setdefault('messsages_timestamp',[])
        chats.append(now)
        chats = [chat for chat in chats if now - chat <= 60]
        if len(chats) > 4:
            await context.bot.restrict_chat_member(chat_id,user_id,ChatPermissions(can_send_messages=False))
            await context.bot.send_message(chat_id,text=f'کاربر {msg.from_user.mention_html()} مسدود شد',parse_mode='HTML')
        ####### abuse #######
        abuse_list = ['فحش']
        for word in msg.text.split(' '):
            if word in abuse_list:
                await context.bot.restrict_chat_member(chat_id,user_id,ChatPermissions(can_send_messages=False))
                await context.bot.send_message(chat_id,text=f'کاربر {msg.from_user.mention_html()} مسدود شد',parse_mode='HTML')
                
    return

async def ban_handler(update:Update,context:ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    sender_user = await context.bot.get_chat_member(user_id=update.message.from_user.id,chat_id=chat_id)
    
    if sender_user.status in ['admin','owner','creator'] and context.chat_data.get('active',False):
        target_user_id = None
        if len(context.args) == 1:
            target_user = context.args[0][1:] if context.args[0].startswith('@') else context.args[0]

            for user_id,values in context.chat_data.items():
                if values.get('username') == target_user:
                    target_user_id = user_id
                    return
        else:
            try:
                target_user_id = update.message.reply_to_message.from_user.id
            except:
                pass
        if target_user_id:
            await context.bot.restrict_chat_member(chat_id,target_user_id,ChatPermissions(can_send_messages=False))
            temp_user = await context.bot.get_chat_member(chat_id,target_user_id)
            await context.bot.send_message(chat_id,text=f'کاربر {temp_user.user.mention_html()} مسدود شد',reply_to_message_id=update.message.id,parse_mode='HTML')
        else:
            await context.bot.send_message(chat_id,text=f'کاربر یافت نشد',reply_to_message_id=update.message.id)

    

        
        # await context.bot.restrict_chat_member(chat_id,target_user_id,ChatPermissions(can_send_messages=False))
        # await context.bot.send_message(chat_id,text=f'کاربر {target_user} مسدود شد',parse_mode='HTML')

async def user_add_handler(update:Update,context:ContextTypes.DEFAULT_TYPE):
    if context.chat_data.get('active',False):
        user_id = update.message.api_kwargs['new_chat_member']['id']
        context.chat_data.setdefault(user_id,{})
        context.chat_data[user_id]['username'] = update.message.api_kwargs['new_chat_member'].get('username',None)
        target_user = await context.bot.get_chat_member(update.message.chat.id,user_id)
        await context.bot.send_message(update.message.chat.id,f'{target_user.user.mention_html()} خوش آمدید',parse_mode='HTML')

async def user_left_handler(update:Update,context:ContextTypes.DEFAULT_TYPE):
    if context.chat_data.get('active',False):
        user_id = update.message.api_kwargs['left_chat_participant']['id']
        try:
            del context.chat_data[user_id]
        except:
            pass

if __name__ == '__main__':
    
    token = ''
    app = ApplicationBuilder().token(token).build()
    print('bot is running...')

    app.add_handler(CommandHandler('start',intro_handler))
    app.add_handler(MessageHandler(filters=filters.StatusUpdate.NEW_CHAT_MEMBERS,callback=user_add_handler))
    app.add_handler(MessageHandler(filters=filters.StatusUpdate.LEFT_CHAT_MEMBER,callback=user_left_handler))
    app.add_handler(MessageHandler(filters=filters.TEXT&~filters.ChatType.PRIVATE&~filters.COMMAND,callback=anti_spam_message))
    app.add_handler(CommandHandler('ban',ban_handler))
    app.run_polling()
