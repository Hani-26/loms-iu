"""Translate account forms and service messages using the shared catalog."""
from .i18n import ui_text

PHRASES = {'Manage accounts': 'إدارة الحسابات',
 'Username': 'اسم المستخدم',
 'Full name': 'الاسم الكامل',
 'First name': 'الاسم الأول',
 'Last name': 'اسم العائلة',
 'Email': 'البريد الإلكتروني',
 'Password': 'كلمة المرور',
 'Roles': 'الأدوار',
 'Name': 'الاسم',
 'Status': 'الحالة',
 'Active': 'نشط',
 'Inactive': 'غير نشط',
 'Edit account': 'تعديل الحساب',
 'Account management': 'إدارة الحسابات',
 'Create an account': 'إنشاء حساب',
 'Add a team member and choose their role in LOMS.': 'أضف عضو هيئة تدريس وحدد دوره في النظام.',
 'Choose one role, or combine Instructor and Coordinator.': 'اختر دوراً واحداً أو اجمع بين المدرس '
                                                            'ومنسق المقرر.',
 'Create account': 'إنشاء الحساب',
 'Cancel': 'إلغاء',
 'All accounts': 'جميع الحسابات',
 'Save changes': 'حفظ التغييرات',
 'Delete account': 'حذف الحساب',
 'Deletion is permanent. Accounts linked to courses or audit history must be deactivated instead.': 'الحذف '
                                                                                                    'نهائي. '
                                                                                                    'عطّل '
                                                                                                    'الحساب '
                                                                                                    'المرتبط '
                                                                                                    'بمقررات '
                                                                                                    'أو '
                                                                                                    'سجل '
                                                                                                    'تغييرات '
                                                                                                    'للحفاظ '
                                                                                                    'على '
                                                                                                    'بياناته.',
 'Type the username to confirm': 'اكتب اسم المستخدم للتأكيد',
 'New password': 'كلمة مرور جديدة',
 'Account active': 'الحساب نشط',
 'Leave blank to keep the current password.': 'اترك الحقل فارغاً للاحتفاظ بكلمة المرور الحالية.',
 'Administrator': 'مسؤول النظام',
 'Coordinator': 'منسق المقرر',
 'Instructor': 'مدرس الشعبة',
 'Department Head': 'رئيس القسم',
 'Quality Reviewer': 'مراجع الجودة',
 'Account created and roles assigned.': 'تم إنشاء الحساب وتعيين أدواره.',
 'Account updated.': 'تم تحديث الحساب.',
 'Account deleted.': 'تم حذف الحساب.',
 'This username is already in use.': 'اسم المستخدم مستخدم مسبقاً.',
 'Only Instructor and Coordinator can be combined.': 'يمكن الجمع بين دور المدرس ومنسق المقرر فقط.',
 'Only instructor and coordinator may be combined': 'يمكن الجمع بين دور المدرس ومنسق المقرر فقط.',
 'Unknown role': 'الدور غير معروف.',
 'Type the exact username to confirm deletion.': 'اكتب اسم المستخدم مطابقاً تماماً لتأكيد الحذف.',
 'You cannot remove your own administrator access or delete your own account.': 'لا يمكنك حذف '
                                                                                'حسابك أو إلغاء '
                                                                                'صلاحيتك كمسؤول.',
 'Keep at least one active administrator.': 'يجب الإبقاء على مسؤول نظام نشط واحد على الأقل.',
 'This account is linked to courses or audit history. Reassign its courses and deactivate the account to preserve its history.': 'هذا '
                                                                                                                                 'الحساب '
                                                                                                                                 'مرتبط '
                                                                                                                                 'بمقررات '
                                                                                                                                 'أو '
                                                                                                                                 'سجل '
                                                                                                                                 'تغييرات. '
                                                                                                                                 'أعد '
                                                                                                                                 'تعيين '
                                                                                                                                 'مقرراته '
                                                                                                                                 'ثم '
                                                                                                                                 'عطّل '
                                                                                                                                 'الحساب '
                                                                                                                                 'للحفاظ '
                                                                                                                                 'على '
                                                                                                                                 'سجله.',
 'Search accounts': 'البحث في الحسابات',
 'Search': 'بحث',
 'All roles': 'جميع الأدوار',
 'All statuses': 'جميع الحالات',
 'Previous': 'السابق',
 'Next': 'التالي',
 'No accounts match these filters.': 'لا توجد حسابات تطابق خيارات البحث.'}

def account_text(message):
    """Translate a known account label or message for the active language."""
    return ui_text(PHRASES[message]) if message in PHRASES else message

PHRASES["أعد تعيين المقررات والشعب غير المعتمدة قبل إزالة الدور أو تعطيل الحساب."] = "أعد تعيين المقررات والشعب غير المعتمدة قبل إزالة الدور أو تعطيل الحساب."
