"""Bilingual interface catalog; entered course content and Arabic exports stay unchanged."""
from django.utils.translation import get_language
from django.utils.functional import lazy

CATALOG = {
'إدارة الحسابات': 'Manage accounts',
'اسم المستخدم': 'Username',
'الاسم الكامل': 'Full name',
'الاسم الأول': 'First name',
'اسم العائلة': 'Last name',
'البريد الإلكتروني': 'Email',
'كلمة المرور': 'Password',
'الأدوار': 'Roles',
'الاسم': 'Name',
'الحالة': 'Status',
'نشط': 'Active',
'غير نشط': 'Inactive',
'تعديل الحساب': 'Edit account',
'إدارة الحسابات': 'Account management',
'إنشاء حساب': 'Create an account',
'أضف عضو هيئة تدريس وحدد دوره في النظام.': 'Add a team member and choose their role in LOMS.',
'اختر دوراً واحداً أو اجمع بين المدرس ومنسق المقرر.': 'Choose one role, or combine Instructor and Coordinator.',
'إنشاء الحساب': 'Create account',
'إلغاء': 'Cancel',
'جميع الحسابات': 'All accounts',
'حفظ التغييرات': 'Save changes',
'حذف الحساب': 'Delete account',
'الحذف نهائي. عطّل الحساب المرتبط بمقررات أو سجل تغييرات للحفاظ على بياناته.': 'Deletion is permanent. Accounts linked to courses or audit history must be deactivated instead.',
'اكتب اسم المستخدم للتأكيد': 'Type the username to confirm',
'كلمة مرور جديدة': 'New password',
'الحساب نشط': 'Account active',
'اترك الحقل فارغاً للاحتفاظ بكلمة المرور الحالية.': 'Leave blank to keep the current password.',
'مسؤول النظام': 'Administrator',
'منسق المقرر': 'Coordinator',
'مدرس الشعبة': 'Instructor',
'رئيس القسم': 'Department Head',
'مراجع الجودة': 'Quality Reviewer',
'تم إنشاء الحساب وتعيين أدواره.': 'Account created and roles assigned.',
'تم تحديث الحساب.': 'Account updated.',
'تم حذف الحساب.': 'Account deleted.',
'اسم المستخدم مستخدم مسبقاً.': 'This username is already in use.',
'يمكن الجمع بين دور المدرس ومنسق المقرر فقط.': 'Only Instructor and Coordinator can be combined.',
'يمكن الجمع بين دور المدرس ومنسق المقرر فقط.': 'Only instructor and coordinator may be combined',
'الدور غير معروف.': 'Unknown role',
'اكتب اسم المستخدم مطابقاً تماماً لتأكيد الحذف.': 'Type the exact username to confirm deletion.',
'لا يمكنك حذف حسابك أو إلغاء صلاحيتك كمسؤول.': 'You cannot remove your own administrator access or delete your own account.',
'يجب الإبقاء على مسؤول نظام نشط واحد على الأقل.': 'Keep at least one active administrator.',
'هذا الحساب مرتبط بمقررات أو سجل تغييرات. أعد تعيين مقرراته ثم عطّل الحساب للحفاظ على سجله.': 'This account is linked to courses or audit history. Reassign its courses and deactivate the account to preserve its history.',
'البحث في الحسابات': 'Search accounts',
'بحث': 'Search',
'جميع الأدوار': 'All roles',
'جميع الحالات': 'All statuses',
'السابق': 'Previous',
'التالي': 'Next',
'لا توجد حسابات تطابق خيارات البحث.': 'No accounts match these filters.',
"الانتقال إلى المحتوى": "Skip to content",
"التنقل داخل الصفحة": "Page navigation",
"معاينة وتصدير": "Preview and export",
'راجع الإضافات وتغييرات الحالات قبل الحفظ. الطلاب غير المذكورين في الملف يحتفظون ببياناتهم ودرجاتهم.': 'Review additions and status changes before saving. Students omitted from the file retain their records and marks.',
'الحالة الجديدة': 'New status',
'الإجراء': 'Action',
'إضافة': 'Add',
'تحديث الحالة': 'Update status',
'دون تغيير': 'Unchanged',
'تأكيد وحفظ القائمة': 'Confirm and save roster',
'إلغاء': 'Cancel',

'خطوات إعداد الشعبة': 'Class setup steps',
'قائمة الطلاب': 'Student roster',
'التقييمات': 'Assessments',
'ربط الأسئلة': 'Question links',
'الدرجات': 'Marks',
'دليل سريع للشعبة': 'Quick class guide',
'استورد الطلاب، ثم أضف التقييمات وأسئلتها واربط كل سؤال بمخرج تعلم واحد على الأقل. أدخل الدرجات وراجع التقديرات، ثم عالج متطلبات التقديم. حفظ الدرجات لا يقدم الشعبة تلقائياً.': 'Import students, add assessments and questions, and link each question to at least one outcome. Enter marks, review grades, then resolve submission requirements. Saving marks does not submit the class.',
'تنزيل نموذج قائمة الطلاب': 'Download roster example',
'البحث عن طالب': 'Find a student',
'اسم الطالب أو رقمه': 'Student name or number',
'عرض الطلاب': 'Show students',
'جميع الطلاب': 'All students',
'درجات ناقصة': 'Missing marks',
'تقدير معدل يدوياً': 'Manual grade override',
'تقدير محسوب تلقائياً': 'Automatically calculated grade',
'تنبيهات المخرجات دون المستهدف': 'Below-target outcome alerts',

'شعبي الدراسية': 'My classes',
'اختر شعبة لمتابعة العمل من حيث توقفت.': 'Choose a class to pick up where you left off.',
'ملخص الشعب': 'Class overview',
'الطلاب المسجلون': 'Student enrollments',
'درجات غير مدخلة': 'Missing marks',
'التقرير قيد المراجعة أو معتمد؛ العرض فقط.': 'The report is under review or approved; view only.',
'ابدأ باستيراد قائمة الطلاب.': 'Start by importing your student roster.',
'أضف التقييمات والأسئلة لبدء إدخال الدرجات.': 'Add assessments and questions to start entering marks.',
'أكمل الدرجات الناقصة ثم راجع متطلبات التقديم.': 'Complete missing marks, then review submission requirements.',
'تم إرسال الشعبة إلى المنسق.': 'This class has been submitted to the coordinator.',
'الدرجات مدخلة. راجع المتطلبات قبل تقديم الشعبة.': 'Marks are entered. Review requirements before submitting.',
'عرض الشعبة': 'View class',
'متابعة العمل': 'Continue',
'تقدم المقرر': 'Course progress',
'الدرجات الناقصة تستثني الطلاب المنسحبين والمحرومين. عدد الطلاب يحسب الطلاب المسجلين في كل شعبة.': 'Missing marks exclude withdrawn and denied students. Student counts include enrollment in each class.',

"نظام قياس مخرجات التعلم": "Learning Outcomes Measurement System",
"قياس مخرجات التعلم": "Learning Outcomes Measurement",
"LOMS · كلية الحديث الشريف": "LOMS · College of Noble Hadith",
"الجامعة الإسلامية بالمدينة المنورة · نظام قياس مخرجات التعلم": "Islamic University of Madinah · Learning Outcomes Measurement System",
"المقررات الدراسية": "Subjects", "المقررات ←": "Subjects →", "تقرير المقرر ←": "Course report →",
"مساحة العمل": "Workspace", "مرحباً بك": "Welcome",
"سجل الدخول للوصول إلى المقررات والشعب المخصصة لك.": "Sign in to access your assigned courses and sections.",
"تسجيل الدخول": "Sign in", "تسجيل الخروج": "Sign out",
"تابع القياس وأكمل تقارير المقررات من مكان واحد.": "Track learning outcomes and complete course reports in one place.",
"فتح تقدم القياس وتقرير المقرر": "Open progress and course report", "عرض المقرر ←": "View course →",
"لا توجد مقررات مخصصة لك حالياً. تواصل مع مسؤول النظام لتعيين الدور والشعب.": "No courses are assigned to you yet. Contact your administrator for role and section assignments.",
"تقدم القياس وتقرير المقرر": "Progress and course report", "الفصل": "Semester", "هـ": "AH",
"هـ · الفصل": "AH · Semester", "· تاريخ التقرير": "· Report date", "الشعب": "Sections",
"أنهى الدراسة": "Finished", "بدأ الدراسة": "Started", "معتمد ومقفل": "Approved and locked",
"مقدم للاعتماد": "Submitted for approval", "شعب مقدمة": "Sections submitted", "مسودة": "Draft",
"هذه النتائج تخص الشعب المسندة إليك فقط.": "These results cover only your assigned sections.",
"مخرجات التعلم": "Learning outcomes", "إضافة مخرج": "Add outcome", "المخرج": "Outcome",
"المستهدف": "Target", "الفعلي": "Actual", "السابق": "Previous", "النتيجة": "Result",
"الشعب وتعليق القياس": "Sections and measurement comment", "مخرج البرنامج:": "Program outcome:",
"تعديل المخرج والتعليق": "Edit outcome and comment", "بيانات ناقصة": "Incomplete data",
"متحقق": "Achieved", "غير متحقق": "Not achieved", "لا يوجد": "Not available",
"الشعبة": "Section", "طالب": "students", "لم تضاف مخرجات التعلم بعد.": "No learning outcomes have been added.",
"لم تضاف شعب.": "No sections have been added.", "قيد الإعداد": "In progress", "مقدمة": "Submitted",
"نتائج الطلاب": "Student results", "التقدير / الحالة": "Grade / status", "العدد": "Count",
"المقام": "Denominator", "النسبة": "Percentage", "محروم": "Denied", "منسحب": "Withdrawn",
"مستمر": "Continuing", "غير مكتمل": "Incomplete", "ناجح": "Pass", "راسب": "Fail",
"أقسام التقرير": "Report narratives", "تحرير الأقسام": "Edit narratives",
"التعليق على نتائج الطلاب": "Comment on student results", "التوصيات": "Recommendations",
"الموضوعات التي لم تغط": "Topics not covered", "خطة التطوير": "Development plan",
"يجب مناقشة خطة التطوير في مجلس القسم وإدراجها في التقرير السنوي للبرنامج.": "The development plan must be discussed in the department council and included in the annual program report.",
"متطلبات التقديم المتبقية (": "Outstanding submission requirements (",
"تقديم تقرير المقرر": "Submit course report", "اعتماد التقرير وقفله": "Approve and lock report",
"تصدير Word": "Export Word", "تصدير PDF": "Export PDF", "إعادة فتح التقرير": "Reopen report",
"إعادة الفتح مع تسجيل السبب": "Reopen and record reason", "تم تقديم الشعبة": "Section submitted",
"استيراد قائمة الطلاب": "Import student roster", "الأعمدة:": "Columns:", ". الحالات:": ". Statuses:",
". الأرقام في Excel بصيغة نصية. يعيد رفع القائمة تحديث الحالات ويحتفظ بالصفوف غير المذكورة.": ". Store student numbers as text in Excel. Reimporting updates statuses and retains omitted rows.",
"استيراد القائمة": "Import roster", "إضافة تقييم": "Add assessment", "إضافة التقييم": "Add assessment",
"الأسئلة وروابط المخرجات": "Questions and outcome links", "إضافة سؤال": "Add question",
"التقييم": "Assessment", "السؤال": "Question", "الدرجة القصوى": "Maximum mark",
"نوع التصحيح": "Marking type", "المخرجات": "Outcomes", "نصفي": "Midterm", "نهائي": "Final",
"قصير": "Quiz", "واجب": "Assignment", "شفهي": "Oral", "اختيار متعدد · المفتاح": "MCQ · Key",
"يدوي": "Manual", "تعديل": "Edit",
"أضف الاختبار النصفي والنهائي، ثم أضف الأسئلة واربطها بالمخرجات.": "Add the midterm and final assessments, then add questions and link outcomes.",
"درجات الأسئلة": "Question marks",
"اترك الدرجة اليدوية فارغة إذا لم تكتمل. الإجابة الفارغة للاختيار المتعدد تحفظ صفراً. إجمالي الاختبار يحتسب السؤال مرة واحدة.": "Leave unfinished manual marks blank. A saved blank MCQ response scores zero. Each question counts once in the exam total.",
"الطالب": "Student", "س": "Q", "· تقييم #": "· Assessment #", "من": "out of",
"إجماليات التقييمات": "Assessment totals", "منتظم": "Active", "الدرجة": "Mark",
"استورد قائمة الطلاب أولاً.": "Import the student roster first.", "حفظ الدرجات والإجابات": "Save marks and responses",
"التقديرات النهائية": "Final letter grades", "التقدير": "Grade", "لم يدخل": "Not entered",
"حفظ التقديرات": "Save grades", "تقديم الشعبة للمنسق": "Submit section to coordinator",
"حفظ": "Save", "تعذر تنفيذ العملية": "Unable to complete the operation",
"صحح البيانات الموضحة ثم أعد المحاولة. لم تحفظ العملية المرفوضة أي تغييرات.": "Correct the listed issues and try again. The rejected operation saved no changes.",
"العودة إلى المقررات": "Back to subjects", "تعريف مخرجات التعلم": "Define learning outcomes",
"السؤال وروابط المخرجات": "Question and outcome links", "تم الحفظ بنجاح": "Saved successfully",
"عملية غير معروفة": "Unknown operation", "المخرج غير موجود في المقرر": "The outcome does not belong to this course.",
"السؤال لا ينتمي إلى الشعبة": "The question does not belong to this section.",
"المعرفة والفهم": "Knowledge and understanding", "المهارات": "Skills",
"القيم والاستقلالية والمسؤولية": "Values, autonomy and responsibility", "المجال": "Domain",
"اختبار نصفي": "Midterm examination", "اختبار نهائي": "Final examination", "اختبار قصير": "Quiz",
"تقييم شفهي": "Oral assessment", "رمز المخرج": "Outcome code", "نص المخرج": "Outcome statement",
"رمز مخرج البرنامج": "Program outcome code", "المستهدف %": "Target %",
"تعليق القياس (مطلوب عند عدم تحقق المستهدف)": "Measurement comment (required below target)",
"تاريخ التقرير الهجري YYYY-MM-DD": "Hijri report date YYYY-MM-DD", "نوع التقييم": "Assessment type",
"رقم السؤال": "Question number", "المخرجات (اختر واحداً على الأقل)": "Outcomes (select at least one)",
"مفتاح الاختيار من متعدد؛ اتركه فارغاً للتصحيح اليدوي": "MCQ answer key; leave blank for manual marking",
"قائمة الطلاب CSV أو XLSX": "Student roster CSV or XLSX", "سبب إعادة الفتح ومرجع التفويض": "Reopening reason and authorization reference",
"· الشعبة": "· Section", "· المستوى الفعلي": "· Actual level", "% · المستهدف": "% · Target",
"لم يسجل تعليق": "No comment recorded", "لم تسجل توصيات": "No recommendations recorded",
"لم تسجل موضوعات": "No topics recorded", "لم تسجل خطة": "No plan recorded",
"تغيير كلمة المرور": "Change password", "تم تغيير كلمة المرور بنجاح": "Password changed successfully",
"إضافة مادة": "Add subject", "اسم المادة / رمز المقرر": "Subject name / course code",
"العام الهجري": "Hijri academic year", "منسق المقرر": "Course coordinator", "رقم الشعبة": "Section number",
"مدرس الشعبة": "Section instructor", "إضافة شعبة": "Add section", "إنشاء المادة": "Create subject",
"حقول إضافية": "Additional fields", "إضافة حقل": "Add field", "اسم الحقل": "Field label", "القيمة": "Value", "إزالة": "Remove",
"اختر الشعب والمدرسين للمادة الجديدة.": "Choose the sections and instructors for the new subject.",
"ليس لديك صلاحية لهذه العملية": "You do not have permission for this operation.",
"لا يمكنك فتح هذا المقرر أو هذه الشعبة": "You cannot access this course or section.",
"التقرير مقفل أو مقدم للاعتماد؛ يلزم إعادة الفتح بواسطة المسؤول بعد الاعتماد": "The report is locked or submitted for approval. An administrator must reopen it after approval.",
"يمكن لمراجع الجودة فتح التقارير المعتمدة فقط": "Quality reviewers can open approved reports only.",
}


def ui_text(value: object) -> str:
    """Translate interface literals without translating stored user-entered content."""
    text = str(value)
    return CATALOG.get(text, text) if (get_language() or "ar").startswith("en") else text


label = lazy(ui_text, str)

CATALOG.update({
"الدرجة والقيمة القصوى يجب أن تكونا أعداداً صحيحة المعنى": "Mark and maximum must be finite numbers.",
"الدرجة خارج النطاق: يجب أن تكون بين صفر والدرجة القصوى": "The mark must be between zero and the maximum.",
"الدرجات تقبل منزلتين عشريتين فقط": "Marks accept at most two decimal places.",
"السؤال ليس اختياراً من متعدد": "This is not a multiple-choice question.",
"انتقال حالة التقرير غير مسموح": "This report state transition is not allowed.",
"سبب وتفويض إعادة الفتح مطلوبان": "A reopening reason and authorization are required.",
"الشعبة لا تنتمي إلى هذا المقرر": "The section does not belong to this course.",
"المخرج لا ينتمي إلى المقرر": "The outcome does not belong to this course.",
"حقول مخرج التعلم غير مكتملة": "The outcome fields are incomplete.",
"المستهدف يجب أن يكون بين صفر و١٠٠ بمنزلتين عشريتين كحد أقصى": "Target must be between 0 and 100 with at most two decimal places.",
"أقسام التقرير غير مكتملة": "The report sections are incomplete.",
"تاريخ التقرير الهجري غير صالح؛ الصيغة YYYY-MM-DD": "Invalid Hijri report date; use YYYY-MM-DD.",
"صيغة التصدير غير مدعومة": "Unsupported export format.",
"الملف فارغ أو يتجاوز ٨ ميغابايت": "The file is empty or exceeds 8 MiB.",
"رأس الملف المطلوب: number,name,status": "Required header: number,name,status",
"لا يحتوي الملف على طلاب": "The file contains no students.",
"تعذر قراءة ملف الطلاب": "Unable to read the roster file.",
"اختر ملف CSV أو XLSX": "Choose a CSV or XLSX file.",
"ملف Excel كبير جداً بعد فك الضغط": "The expanded Excel file is too large.",
"نوع التقييم غير صالح": "Invalid assessment type.",
"الاختبار موجود بالفعل": "This examination already exists.",
"الاختبار لا ينتمي إلى الشعبة": "The assessment does not belong to this section.",
"يجب ربط السؤال بمخرج واحد على الأقل من المقرر": "Link the question to at least one outcome in this course.",
"السؤال لا ينتمي إلى الاختبار": "The question does not belong to this assessment.",
"رقم السؤال مكرر": "Duplicate question number.",
"تقدير أو طالب غير صالح": "Invalid grade or student.",
"الدرجة مكررة أو تخص طالباً أو سؤالاً خارج الشعبة": "The mark is duplicated or refers to a student or question outside this section.",
"درجة السؤال اليدوي مطلوبة": "A manual question mark is required.",
"لا يمكن تغيير نوع سؤال له درجات محفوظة": "Cannot change the type of a question with saved marks.",
"يلزم مستخدم مسجل ونشط": "An active registered user is required.",
"لا يوجد دور مسجل للمستخدم": "No role is assigned to this user.",
"المقرر غير موجود": "Course not found.",
"بيانات غير صالحة أو مكررة؛ لم يتم حفظ أي تغيير": "Invalid or duplicate data; no changes were saved.",
"المقرر أو السجل المطلوب غير موجود": "The requested course or record does not exist.",
"لا توجد شعب": "No sections exist.", "لا توجد مخرجات تعلم": "No learning outcomes exist.",
"لا يوجد طالب مشمول": "No included students", "لا يوجد سؤال مرتبط": "No linked question",
"درجة قصوى غير صالحة": "Invalid maximum mark", "درجات مفقودة": "Missing marks",
"لا توجد درجات محفوظة": "No saved marks", "يجب إنشاء الاختبار النصفي والنهائي": "Create the midterm and final examinations",
"اختبار دون أسئلة": "Assessment has no questions", "لم تقدم بعد": "Not submitted yet",
"لا يوجد مستوى فعلي للمقرر": "No course actual level",
"تعليق القياس مفقود (أقل من المستهدف)": "Missing measurement comment (below target)",
"يجب أن يكون لكل شعبة رقم فريد ومدرس صالح.": "Each section needs a unique number and a valid instructor.",
"أضف شعبة واحدة على الأقل وعين مدرسها.": "Add at least one section and assign its instructor.",
"لا يمكنك تعيين هذا المنسق.": "You cannot assign this coordinator.",
"بيانات المادة غير صالحة أو مكررة؛ تحقق من الرمز والعام الهجري والفصل.": "Invalid or duplicate subject: check the course code, Hijri year and semester.",
"يوجد مجال بهذا الاسم العربي أو الإنجليزي بالفعل.": "A domain with this Arabic or English name already exists.",
"أدخل اسم المجال بالعربية والإنجليزية (١٢٠ حرفاً لكل اسم كحد أقصى).": "Enter Arabic and English domain names (up to 120 characters each).",
})


def error_text(value: object) -> str:
    """Translate domain diagnostics in presentation, retaining the pure domain layer."""
    import re
    text = str(value)
    if not (get_language() or "ar").startswith("en"):
        return {en: ar for ar, en in CATALOG.items()}.get(text, text)
    translated = []
    for line in text.splitlines():
        if line in CATALOG:
            translated.append(CATALOG[line])
            continue
        line = re.sub(r"الشعبة (.*?):", r"Section \1:", line)
        line = re.sub(r"المخرج (.*?):", r"Outcome \1:", line)
        line = line.replace("؛ المخرج ", "; Outcome ")
        line = re.sub(r"درجات الطالب (.*?) غير مكتملة", r"Student \1: incomplete marks", line)
        line = re.sub(r"تقدير الطالب (.*?) مفقود", r"Student \1: missing grade", line)
        line = re.sub(r"السؤال (.*?) دون مخرج", r"Question \1 has no linked outcome", line)
        line = re.sub(r"السطر (.*?): ثلاثة حقول مطلوبة", r"Row \1: three fields are required", line)
        line = re.sub(r"السطر (.*?): طالب مكرر أو قيمة غير صالحة", r"Row \1: duplicate student or invalid value", line)
        line = re.sub(r"رقم الطالب (.*?) مسجل باسم مختلف", r"Student \1 is registered with a different name", line)
        line = re.sub(r"الطالب (.*?) مسجل في شعبة أخرى للمقرر", r"Student \1 is already enrolled in another section of this course", line)
        # Exact diagnostic tails only: do not translate arbitrary names or report text.
        for ar in ("لا يوجد طالب مشمول", "لا يوجد سؤال مرتبط", "درجة قصوى غير صالحة", "درجات مفقودة", "لا توجد درجات محفوظة", "يجب إنشاء الاختبار النصفي والنهائي", "اختبار دون أسئلة", "لم تقدم بعد", "لا يوجد مستوى فعلي للمقرر", "تعليق القياس مفقود (أقل من المستهدف)"):
            line = line.replace(ar, CATALOG[ar])
        translated.append(line)
    return "\n".join(translated)

CATALOG.update({
    'اسم المقرر': 'Course title',
    'القسم العلمي': 'Academic department',
    'البرنامج الأكاديمي': 'Academic program',
    'مكان تقديم المقرر': 'Course location',
    'أسباب الاختلاف أو عدم التغطية': 'Reason for uncovered topics',
    'مدى التأثير على مخرجات التعلم': 'Impact on learning outcomes',
    'الإجراءات التعويضية': 'Compensatory actions',
    'الإجراءات': 'Development actions',
    'الدعم المطلوب': 'Support required',
    "تعذر إنشاء ملف PDF من قالب التقرير. يمكنك تنزيل نسخة Word.": "The report template could not be converted to PDF. You can download the Word version.",
})

CATALOG["تصدير Excel والرسوم البيانية"] = "Export Excel with charts"

CATALOG.update({
    "استيراد درجات الأسئلة": "Import question marks",
    "نزّل قالب الشعبة، ثم أدخل الدرجة أو إجابة الاختيار المتعدد في العمود الأخير. تُتجاهل الخلايا الفارغة. احفظ أرقام الطلاب كنص. يمكنك رفع ملف Excel أو CSV.": "Download the section template, then enter the mark or multiple-choice response in the last column. Blank cells are skipped. Keep student numbers as text. Upload an Excel or CSV file.",
    "تنزيل قالب الدرجات Excel": "Download Excel marks template",
    "معاينة التغييرات": "Preview changes",
    "الدرجة الجديدة": "New mark",
    "الإجابة المستوردة": "Imported response",
    "تأكيد وحفظ الدرجات": "Confirm and save marks",
    "لا توجد تغييرات للحفظ": "No changes to save",
    "المعاينة منتهية أو غير صالحة. أعد رفع الملف": "The preview expired or is invalid. Upload the file again.",
    "تغيرت البيانات بعد المعاينة. أعد رفع الملف ومعاينته": "Data changed after the preview. Upload and preview the file again.",
    "ملف الدرجات فارغ أو يتجاوز ٢ ميغابايت": "The marks file is empty or exceeds 2 MB.",
    "تعذر قراءة ملف الدرجات": "The marks file could not be read.",
    "الحد الأقصى 5000 صف في كل عملية استيراد": "Each import can contain up to 5,000 rows.",
    "رأس الملف المطلوب: student_number,question_id,mark_or_response": "Required columns: student_number,question_id,mark_or_response",
})

CATALOG.update({
    "كيف حُسبت النتيجة؟": "How was this calculated?",
    "النتيجة للشعب المسندة إليك": "Result for your assigned sections",
    "نتيجة المقرر": "Course result",
    "يُضرب متوسط كل شعبة بعد التقريب في عدد طلابها المشمولين، ثم يُقسم المجموع على إجمالي الطلاب المشمولين.": "Multiply each rounded section average by its included student count, add the contributions, then divide by the total included students. Round the result to the nearest whole percentage, with half rounded up.",
    "تظهر النتيجة بعد اكتمال قياس جميع الشعب المعروضة.": "The result is available once all displayed sections have a measured result.",
    "الطلاب المشمولون": "Included students",
    "المستبعدون (منسحب أو محروم)": "Excluded (withdrawn or denied)",
    "متوسط الشعبة قبل التقريب": "Section average before rounding",
    "المساهمة الموزونة": "Weighted contribution",
    "الأسئلة المرتبطة ودرجات الطلاب": "Linked questions and student scores",
    "نسبة الطالب هي مجموع درجات الأسئلة المرتبطة مقسوماً على مجموع درجاتها القصوى. تحسب الشعبة متوسط هذه النسب ثم تقربه إلى أقرب عدد صحيح (النصف فأكثر إلى الأعلى).": "A student's percentage is their total on linked questions divided by the available marks. The section averages these percentages and rounds to the nearest whole number, with half rounded up.",
    "مجموع الدرجات المرتبطة": "Linked marks total",
})

CATALOG.update({"الاختبار الفصلي": "Midterm examination", "الاختبار النهائي": "Final examination", "اختبار شفهي": "Oral examination"})

CATALOG.update({
    "استخدم Enter للانتقال إلى الخلية التالية، وShift+Enter للعودة، وShift مع سهم أعلى أو أسفل للتنقل بين الطلاب في السؤال نفسه.": "Use Enter for the next cell, Shift+Enter for the previous cell, and Shift+Up or Shift+Down to move between students on the same question.",
    "إجابة الطالب": "Response for student",
    "درجة الطالب": "Mark for student",
})

CATALOG.update({
    "نسخ إعداد مقرر سابق": "Reuse previous course setup",
    "الإعداد المعتمد السابق": "Previous approved setup",
    "تنسخ التقييمات والأسئلة للشعب ذات الأرقام المطابقة فقط. تبقى سجلات الطلاب والدرجات وحالة التقرير كما هي.": "Assessments and questions are copied for matching section numbers only. Student records, marks, and approval status are left as they are.",
    "تقييمات": "assessments",
    "أسئلة": "questions",
    "لا توجد شعب مطابقة. ستنسخ المخرجات فقط.": "There are no matching sections. Only outcomes will be copied.",
    "تأكيد نسخ الإعداد": "Confirm setup reuse",
    "يمكن نسخ الإعداد فقط إلى مسودة لا تحتوي على مخرجات أو تقييمات": "Setup can only be copied into a draft with no outcomes or assessments.",
    "لا يوجد إعداد معتمد سابق متاح لهذا المقرر": "There is no earlier approved setup available for this course.",
    "تغير الإعداد السابق. راجع المعاينة مرة أخرى": "The source setup changed. Review the preview again.",
})

CATALOG.update({
    "قائمة مراجعة التقارير": "Report review queue",
    "الإجراء التالي": "Next action",
    "رئيس القسم يراجع التقرير": "Department head reviews the report",
    "المنسق يتحقق من اكتمال الشعب": "Coordinator checks section completion",
    "المدرسون يكملون بيانات الشعب": "Instructors complete section data",
    "لا توجد تقارير للمراجعة": "No reports to review",
    "خريطة مخرجات البرنامج": "Program outcome map",
    "تعرض الخريطة مخرجات المقررات المعتمدة حسب رمز مخرج البرنامج.": "The map groups approved course outcomes by their program outcome code.",
    "لا توجد مخرجات معتمدة مرتبطة بالبرنامج": "No approved outcomes are linked to a program outcome",
})

CATALOG.update({
    "متابعة التحسين": "Improvement follow-up",
    "إجراء التحسين السابق": "Previous improvement action",
    "إجراء التحسين": "Improvement action",
    "مسؤول التنفيذ": "Action owner",
    "تاريخ المتابعة (ميلادي)": "Follow-up date (Gregorian)",
    "لم يسجل إجراء تحسين": "No improvement action recorded",
    "يمكن تسجيل إجراء تحسين لمخرج دون المستهدف فقط": "An improvement action can only be recorded for an outcome below target.",
    "أكمل بيانات إجراء التحسين": "Complete the improvement action details.",
})
CATALOG["تلقائي"] = "Automatic"
CATALOG.update({
    "حذف الشعبة": "Remove section",
    "اختر السنة": "Select year",
    "اختر الفصل": "Select semester",
    "اختر تاريخ تقرير صالحاً من القوائم.": "Select a valid report date from the menus.",
    "تاريخ التقرير": "Report date",
    "ميلادي": "Gregorian",
    "هجري": "Hijri",
    "السنة": "Year",
    "الشهر": "Month",
    "اليوم": "Day",
    "السنة الميلادية": "Gregorian year",
    "الشهر الميلادي": "Gregorian month",
    "اليوم الميلادي": "Gregorian day",
    "السنة الهجرية": "Hijri year",
    "الشهر الهجري": "Hijri month",
    "اليوم الهجري": "Hijri day",
    "يلزم تفعيل JavaScript لاختيار التاريخ.": "Enable JavaScript to select the date.",
})

CATALOG.update({
    "معاينة التقرير": "Preview report",
    "فتح المعاينة في تبويب جديد": "Open preview in a new tab",
    "سلة المقررات المحذوفة": "Course trash",
    "حذف نهائي": "Delete permanently",
    "تأكيد الحذف النهائي": "Confirm permanent deletion",
    "سيُحذف هذا المقرر وشعبه ودرجاته. لا يمكن التراجع.": "This deletes the course, its sections, and their grades. It cannot be undone.",
    "يمكن حذف المسودات الموجودة في السلة فقط.": "Only drafts in the trash can be permanently deleted.",
    "تم حذف المقرر نهائياً.": "Course permanently deleted.",
    "التراجع عن آخر عملية سلة": "Undo last trash action",
    "المقررات في السلة": "Courses in trash",
    "استعادة": "Restore",
    "السلة فارغة": "Trash is empty",
    "نقل مسودات فصل إلى السلة": "Move semester drafts to trash",
    "تنقل مسودات الفصل المتاحة لك مع شعبها وبياناتها. يمكنك استعادتها من السلة.": "Move the semester drafts you manage, including their sections and data. You can restore them from the trash.",
    "نقل المسودات المعروضة إلى السلة": "Move these drafts to trash",
    "لا توجد مسودات متاحة للنقل": "No drafts available to move",
    "نقل المقرر إلى السلة": "Move course to trash",
    "تأكيد النقل إلى السلة": "Confirm move to trash",
    "لا توجد عملية سلة قابلة للتراجع": "There is no trash action to undo.",
    "لا توجد مقررات متاحة لهذه العملية": "No courses are available for this action.",
    "يمكن نقل المسودات فقط. تحقق من الحالة الحالية للمقررات": "Only drafts can be moved. Check the current course status.",
    "تغيرت المقررات بعد العملية الأخيرة": "The courses changed after the last action.",
})
CATALOG.update({"قائمة الحساب": "Account menu", "الحساب": "Account"})

CATALOG.update({
    "استيراد من ملف الكلية": "Import from the faculty workbook",
    "اختر ورقة الشعبة من ملف الكلية. أدخل أرقام الطلاب المسجلين حسب ترتيب أعمدة الدرجات المعبأة من D فصاعداً. أضف الأسئلة وحدد درجاتها القصوى في النظام قبل الاستيراد.": "Enter the faculty worksheet name and the enrolled student numbers in populated Excel column order, starting at D. Set up the matching questions and their maximum marks in LOMS first.",
    "اسم ورقة Excel": "Excel worksheet name",
    "أرقام الطلاب بالترتيب (افصل بينها بمسافة أو سطر)": "Student numbers in order (separate with spaces or new lines)",
})

CATALOG["ملف تقرير الكلية يحتوي على درجات بلا أرقام طلاب. ارفعه من استيراد درجات الأسئلة بعد إعداد القائمة."] = "The faculty report contains marks without student numbers. Use Import question marks after setting up your roster."

CATALOG.update({'البحث عن مقرر أو شعبة أو مدرس': 'Find a course, section or instructor',
 'جميع الفصول': 'All semesters',
 'مسح البحث': 'Clear search',
 'تعيين المدرسين والمنسق': 'Assign instructors and coordinator',
 'حفظ التعيينات': 'Save assignments',
 'تم حفظ تعيينات المقرر.': 'Course assignments saved.',
 'تكررت الشعبة في الطلب. أعد تحميل الصفحة.': 'Duplicate section in request. Reload the page.',
 'يمكنك لصق نطاق من Excel. راجع التغييرات ثم اضغط حفظ الدرجات. الخلايا الفارغة لا تغير الدرجات المحفوظة.': 'Paste '
                                                                                                           'a '
                                                                                                           'range '
                                                                                                           'from '
                                                                                                           'Excel, '
                                                                                                           'review '
                                                                                                           'changes, '
                                                                                                           'then '
                                                                                                           'save '
                                                                                                           'marks. '
                                                                                                           'Blank '
                                                                                                           'cells '
                                                                                                           'preserve '
                                                                                                           'existing '
                                                                                                           'marks.',
 'مراجعة التقرير قبل التقديم': 'Review report before submission',
 'تأكيد تقديم تقرير المقرر': 'Confirm course report submission',
 'تقديرات معدلة يدوياً': 'Manual grade overrides',
 'راجع المخرجات والمستهدفات وربط الأسئلة بعد النسخ لتناسب الفصل الحالي.': 'Review copied outcomes, '
                                                                          'targets and question '
                                                                          'links for the current '
                                                                          'semester.',
 'مراجعة التقرير واعتماده': 'Review and approve report',
 'التغييرات بعد إعادة الفتح': 'Changes since reopening',
 'أحدث ١٠٠ تغيير من إجمالي': 'Latest 100 changes out of',
 'التاريخ': 'Date',
 'المستخدم': 'User',
 'السجل': 'Record',
 'الحقل': 'Field',
 'الجديد': 'New value',
 'لا توجد تغييرات بعد إعادة الفتح.': 'No changes since reopening.',
 'لم تتم إعادة فتح التقرير.': 'This report has not been reopened.',
 'استيراد درجات Blackboard': 'Import Blackboard grades',
 'عمود رقم الطالب': 'Student ID column',
 'تجاهل العمود': 'Ignore column',
 'التقدير النهائي': 'Final letter grade',
 'ملف الدرجات': 'Grade file',
 'رفع الملف': 'Upload file',
 'السؤال أو التقدير': 'Question or grade',
 'اختر ملف CSV أو TSV أو XLSX. لملف Excel تقرأ الورقة الأولى. احفظ أرقام الطلاب كنص. اربط درجات الأسئلة أو التقدير الحرفي النهائي فقط؛ إجمالي التقييم لا يحدد درجات أسئلته. الخلايا الفارغة تحفظ القيم الحالية.': 'Upload '
                                                                                                                                                                                                                  'CSV, '
                                                                                                                                                                                                                  'TSV '
                                                                                                                                                                                                                  'or '
                                                                                                                                                                                                                  'XLSX. '
                                                                                                                                                                                                                  'For '
                                                                                                                                                                                                                  'Excel, '
                                                                                                                                                                                                                  'the '
                                                                                                                                                                                                                  'first '
                                                                                                                                                                                                                  'worksheet '
                                                                                                                                                                                                                  'is '
                                                                                                                                                                                                                  'read. '
                                                                                                                                                                                                                  'Keep '
                                                                                                                                                                                                                  'student '
                                                                                                                                                                                                                  'IDs '
                                                                                                                                                                                                                  'as '
                                                                                                                                                                                                                  'text. '
                                                                                                                                                                                                                  'Map '
                                                                                                                                                                                                                  'question '
                                                                                                                                                                                                                  'marks '
                                                                                                                                                                                                                  'or '
                                                                                                                                                                                                                  'final '
                                                                                                                                                                                                                  'letter '
                                                                                                                                                                                                                  'grades. '
                                                                                                                                                                                                                  'An '
                                                                                                                                                                                                                  'assessment '
                                                                                                                                                                                                                  'total '
                                                                                                                                                                                                                  'cannot '
                                                                                                                                                                                                                  'determine '
                                                                                                                                                                                                                  'individual '
                                                                                                                                                                                                                  'question '
                                                                                                                                                                                                                  'marks. '
                                                                                                                                                                                                                  'Blank '
                                                                                                                                                                                                                  'cells '
                                                                                                                                                                                                                  'preserve '
                                                                                                                                                                                                                  'current '
                                                                                                                                                                                                                  'values.',
 'التقديرات الحرفية المستوردة تحفظ كتعديل يدوي. يمكنك اختيار تلقائي لاحقاً.': 'Imported letter '
                                                                              'grades are saved as '
                                                                              'manual overrides. '
                                                                              'You can select '
                                                                              'Automatic later.',
 'تعديل التقدير يدوياً': 'Manual grade override',
 'المقرر': 'Course',
 'التقرير': 'Report',
 'منسق المقرر': 'Course coordinator',
 'مدرس الشعبة': 'Section instructor'})

CATALOG["أسئلة الاختيار المتعدد تحتاج إجابات الطلاب للتصحيح التلقائي؛ استخدم استيراد درجات الأسئلة لإجاباتها."] = "MCQ questions need student responses for automatic marking. Use Import question marks for those responses."

CATALOG.update({
    "إضافة طالب": "Add student", "إضافة الطالب": "Add student",
    "الرقم الجامعي": "University ID", "اسم الطالب": "Student name", "حالة الطالب": "Student status",
    "تمت إضافة الطالب إلى الشعبة.": "Student added to the section.",
    "الطالب مسجل بالفعل في هذه الشعبة.": "This student is already enrolled in this section.",
    "إضافة الطلاب واستيرادهم متاحان لمدرس الشعبة المعيّن. أنت تعرض الشعبة دون صلاحية تعديل قائمتها.": "The assigned section instructor can add or import students. You are viewing this section without roster editing access.",
})

CATALOG["يمكن لمدرس الشعبة المعيّن أو مسؤول النظام إضافة الطلاب يدوياً. أنت تعرض الشعبة دون صلاحية تعديل قائمتها."] = "The assigned instructor or an administrator can add students manually. You are viewing this section without roster editing access."

CATALOG.update({'توجد تغييرات أحدث': 'Newer changes were saved',
 'لم تحفظ هذه المحاولة. قارن إدخالاتك بالقيم الحالية ثم افتح النسخة الأحدث وأعد تطبيق التغييرات المطلوبة.': 'This '
                                                                                                            'attempt '
                                                                                                            'was '
                                                                                                            'not '
                                                                                                            'saved. '
                                                                                                            'Compare '
                                                                                                            'your '
                                                                                                            'entries '
                                                                                                            'with '
                                                                                                            'the '
                                                                                                            'current '
                                                                                                            'values, '
                                                                                                            'then '
                                                                                                            'open '
                                                                                                            'the '
                                                                                                            'latest '
                                                                                                            'version '
                                                                                                            'and '
                                                                                                            'reapply '
                                                                                                            'the '
                                                                                                            'changes '
                                                                                                            'you '
                                                                                                            'want.',
 'القيمة المحفوظة الآن': 'Currently saved value',
 'إدخالك في هذه المحاولة': 'Your proposed value',
 'فتح أحدث بيانات الشعبة': 'Open latest section data',
 'فتح أحدث بيانات الصفحة': 'Open latest page data',
 'تغيرت بيانات الشعبة بعد فتح الصفحة. راجع القيم المحفوظة قبل إعادة المحاولة.': 'Section data '
                                                                                'changed after you '
                                                                                'opened the page. '
                                                                                'Review the saved '
                                                                                'values before '
                                                                                'trying again.',
 'تغيرت بيانات الشعبة. أعد فتح صفحة الحالة وراجع البيانات قبل الحفظ.': 'Section data changed. '
                                                                       'Reopen the status page and '
                                                                       'review the latest data '
                                                                       'before saving.',
 'أعد تعيين المقررات والشعب غير المعتمدة قبل إزالة الدور أو تعطيل الحساب.': 'Reassign unapproved '
                                                                            'courses and sections '
                                                                            'before removing the '
                                                                            'role or deactivating '
                                                                            'the account.',
 'المقررات والشعب المرتبطة بالحساب': 'Courses and sections assigned to this account',
 'أعد تعيين العمل غير المعتمد قبل إزالة دور المدرس أو المنسق أو تعطيل الحساب. يحتفظ العمل المعتمد بسجله التاريخي.': 'Reassign '
                                                                                                                    'unfinished '
                                                                                                                    'work '
                                                                                                                    'before '
                                                                                                                    'removing '
                                                                                                                    'an '
                                                                                                                    'instructor/coordinator '
                                                                                                                    'role '
                                                                                                                    'or '
                                                                                                                    'deactivating '
                                                                                                                    'the '
                                                                                                                    'account. '
                                                                                                                    'Approved '
                                                                                                                    'work '
                                                                                                                    'retains '
                                                                                                                    'its '
                                                                                                                    'historical '
                                                                                                                    'staff '
                                                                                                                    'record.',
 'عرض التقرير المقدم للاعتماد': 'View report awaiting approval',
 'أضف الطلاب يدوياً أو استورد قائمة الطلاب.': 'Add students manually or import the roster.',
 'لا توجد نتائج مطابقة. جرّب تغيير البحث أو مسحه.': 'No matching results. Change or clear your '
                                                    'search.',
 'لا توجد تقارير معتمدة متاحة للمراجعة حتى الآن.': 'No approved reports are available for review '
                                                   'yet.',
 'تعديل حالة الطالب': 'Edit student status',
 'حفظ الحالة': 'Save status',
 'تم تحديث حالة الطالب وحفظ سجل التغيير.': 'Student status updated and the change recorded.',
 'تحفظ درجات الطالب وسجلاته. يعاد حساب النتائج وفق الحالة الجديدة، وتحتاج الشعبة إلى مراجعة تقديمها مجدداً عند التغيير.': 'Marks '
                                                                                                                          'and '
                                                                                                                          'history '
                                                                                                                          'are '
                                                                                                                          'retained. '
                                                                                                                          'Results '
                                                                                                                          'are '
                                                                                                                          'recalculated '
                                                                                                                          'for '
                                                                                                                          'the '
                                                                                                                          'new '
                                                                                                                          'status. '
                                                                                                                          'After '
                                                                                                                          'a '
                                                                                                                          'change, '
                                                                                                                          'review '
                                                                                                                          'the '
                                                                                                                          'section '
                                                                                                                          'and '
                                                                                                                          'submit '
                                                                                                                          'it '
                                                                                                                          'again.',
 'فتح أحدث بيانات الحالة': 'Open latest status data',
 'رمز مخرج التعلم موجود بالفعل. استخدم تعديل المخرج.': 'This outcome code already exists. Use Edit '
                                                       'outcome.',
 'طالب أو حالة غير صالحة.': 'Invalid student or status.',
 'الطالب لا ينتمي إلى هذه الشعبة.': 'The student is not enrolled in this section.'})

CATALOG["طالب مسجل"] = "enrolled students"


CATALOG["يجري تجهيز تقرير آخر. يرجى المحاولة مرة أخرى بعد قليل."] = (
    "Another report is being prepared. Please try again shortly."
)


CATALOG["اختر أعضاء هيئة تدريس نشطين بالأدوار المطلوبة."] = "Select active staff with the required teaching roles."
