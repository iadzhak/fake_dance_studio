from starlette_admin import IntegerField, StringField, BooleanField
from starlette_admin.contrib.sqla import ModelView


class TeacherView(ModelView):
    key = 'teacher'
    icon = 'fa-solid fa-user-tie'

    menu_label = 'Преподаватели'
    display_name = 'Преподаватель'

    fields = [
        IntegerField("id"),
        StringField("name", label="Имя"),
        StringField("surname", label="Фамилия"),
        BooleanField("is_booking_available", label="Запись открыта"),
    ]
    inline_editable_fields = ['is_booking_available']
    show_pk_in_forms = True
