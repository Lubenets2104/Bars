"""seed users and departments

Revision ID: a00000000001_seed_users
Revises: 01915ffbc7fd
Create Date: 2026-07-02 19:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a00000000001_seed_users'
down_revision: Union[str, Sequence[str], None] = '01915ffbc7fd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Departments
    op.execute("""
        INSERT INTO departments (id, name, code) VALUES
            ('dep-management', 'Руководство', 'MNG'),
            ('dep-hr', 'HR', 'HR'),
            ('dep-it', 'IT', 'IT'),
            ('dep-legal', 'Юридический отдел', 'LEG'),
            ('dep-finance', 'Финансы', 'FIN'),
            ('dep-product', 'Продуктовая команда', 'PRD')
        ON CONFLICT (id) DO NOTHING;
    """)
    
    # Roles
    op.execute("""
        INSERT INTO roles (id, code, name, description) VALUES
            ('role-super-admin', 'super_admin', 'Суперадминистратор', 'Полный доступ к базе знаний, личным файлам, пользователям и настройкам.'),
            ('role-hr-admin', 'hr_admin', 'HR-администратор', 'Ведение HR-регламентов, материалов адаптации и онбординга.'),
            ('role-it-admin', 'it_admin', 'IT-администратор', 'Ведение IT-инструкций, доступов, VPN, оборудования и сервисных регламентов.'),
            ('role-manager', 'manager', 'Руководитель', 'Доступ к общей базе знаний и файлам, которыми поделились сотрудники.'),
            ('role-employee', 'employee', 'Сотрудник', 'Базовый доступ к общей базе знаний и личным документам.'),
            ('role-intern', 'intern', 'Стажёр', 'Ограниченный доступ: общая база знаний, личные файлы и документы по списку.')
        ON CONFLICT (id) DO NOTHING;
    """)
    
    # Users
    op.execute("""
        INSERT INTO users (id, name, email, role_code, role_label, department_id, position, is_active) VALUES
            ('user-super-admin', 'Алексей Громов', 'alexey.gromov@bars.local', 'super_admin', 'Суперадминистратор', 'dep-management', 'Операционный директор', true),
            ('user-hr', 'Марина Волкова', 'marina.volkova@bars.local', 'hr_admin', 'HR-партнёр', 'dep-hr', 'HR-партнёр', true),
            ('user-it', 'Даниил Козлов', 'daniil.kozlov@bars.local', 'it_admin', 'Системный администратор', 'dep-it', 'Системный администратор', true),
            ('user-legal', 'Ирина Соколова', 'irina.sokolova@bars.local', 'employee', 'Юрист', 'dep-legal', 'Юрисконсульт', true),
            ('user-finance', 'Павел Смирнов', 'pavel.smirnov@bars.local', 'employee', 'Финансист', 'dep-finance', 'Финансовый аналитик', true),
            ('user-manager', 'Антон Орлов', 'anton.orlov@bars.local', 'manager', 'Руководитель', 'dep-product', 'Руководитель команды', true),
            ('user-intern', 'Семён Лубенец', 'semen.lubenets@bars.local', 'intern', 'Стажёр', 'dep-product', 'Фронтенд-стажёр', true)
        ON CONFLICT (id) DO NOTHING;
    """)


def downgrade() -> None:
    op.execute("DELETE FROM users WHERE id LIKE 'user-%'")
    op.execute("DELETE FROM roles WHERE id LIKE 'role-%'")
    op.execute("DELETE FROM departments WHERE id LIKE 'dep-%'")
