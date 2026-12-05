from starlette_admin import IntegerField, StringField, BooleanField, NumberField
from starlette_admin.contrib.sqla import ModelView


class ClientView(ModelView):
    key = 'client'
    icon = 'fa-solid fa-people-group'

    menu_label = 'Клиенты'
    display_name = 'Клиент'

    fields = [
        IntegerField('id'),
        StringField('name', label='Имя'),
        StringField('surname', label='Фамилия'),
        StringField('phone', label='Телефон'),
        NumberField('tg_id', label='Telegram ID'),
        BooleanField('ai_response', label='Ответ ИИ')
    ]
    inline_editable_fields = ['ai_response']
