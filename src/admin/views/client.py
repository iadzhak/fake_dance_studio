from starlette_admin import IntegerField, StringField, BooleanField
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
        StringField('tg_username', label='@telegram'),
        BooleanField('ai_response', label='Ответ ИИ')
    ]
    inline_editable_fields = ['ai_response']
