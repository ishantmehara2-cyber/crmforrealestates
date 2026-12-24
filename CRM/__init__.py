import sys
import pymysql

pymysql.install_as_MySQLdb()

# Python 3.14+ Django Context.__copy__ compatibility patch
if sys.version_info >= (3, 14):
    from copy import copy
    from django.template.context import Context, BaseContext

    def _patched_context_copy(self):
        obj = self.__self__ if isinstance(self, super) else self
        cls = type(obj)
        duplicate = cls.__new__(cls)
        duplicate.dicts = obj.dicts[:]
        duplicate.autoescape = getattr(obj, 'autoescape', True)
        duplicate.use_l10n = getattr(obj, 'use_l10n', None)
        duplicate.use_tz = getattr(obj, 'use_tz', None)
        duplicate.template_name = getattr(obj, 'template_name', 'unknown')
        duplicate.template = getattr(obj, 'template', None)
        duplicate.render_context = copy(getattr(obj, 'render_context', None))
        if hasattr(obj, 'request'):
            duplicate.request = obj.request
        if hasattr(obj, '_processors'):
            duplicate._processors = obj._processors
        if hasattr(obj, '_processors_index'):
            duplicate._processors_index = obj._processors_index
        return duplicate

    Context.__copy__ = _patched_context_copy
    BaseContext.__copy__ = _patched_context_copy
