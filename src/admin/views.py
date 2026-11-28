from starlette_admin.contrib.sqla import ModelView


class TeacherView(ModelView):
    key = 'teacher'
    icon = 'fa-solid fa-user-tie'

    menu_label = 'Преподаватели'
    display_name = 'Преподаватель'

    fields = [
        'id', 'name', 'surname'
    ]
    show_pk_in_forms = True


