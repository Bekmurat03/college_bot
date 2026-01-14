"""
Pages package
"""
from . import _users as users
from . import _groups as groups
from . import _teachers as teachers
from . import _students as students
from . import _schedule as schedule
from . import __archive as archive
from . import _reports as reports

__all__ = ['users', 'groups', 'teachers', 'students', 'schedule', 'archive', 'reports']
