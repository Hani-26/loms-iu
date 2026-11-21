/* Shared hover/focus help. Tooltips describe controls without triggering actions. */
(() => {
  const ar = document.documentElement.lang.startsWith("ar");
  const t = (en, arabic) => (ar ? arabic : en);
  const tips = [
    [
      /account-trigger/,
      "Open your account, language and sign-out options.",
      "فتح خيارات الحساب واللغة وتسجيل الخروج.",
    ],
    [
      /password\/change/,
      "Change your password using your current password.",
      "تغيير كلمة المرور باستخدام كلمة المرور الحالية.",
    ],
    [
      /logout/,
      "Sign out of your account on this browser.",
      "تسجيل الخروج من حسابك في هذا المتصفح.",
    ],
    [
      /language/,
      "Switch the interface between Arabic and English.",
      "التبديل بين الواجهة العربية والإنجليزية.",
    ],
    [
      /login/,
      "Sign in using the username and password you entered.",
      "تسجيل الدخول باسم المستخدم وكلمة المرور المدخلين.",
    ],
    [
      /export\/xlsx/,
      "Download the Excel workbook with tables and charts.",
      "تنزيل ملف Excel بالجداول والرسوم البيانية.",
    ],
    [
      /export\/docx/,
      "Download the course report as a Word document.",
      "تنزيل تقرير المقرر بصيغة Word.",
    ],
    [/export\/pdf/, "Download the course report as a PDF.", "تنزيل تقرير المقرر بصيغة PDF."],
    [/preview/, "View the report before downloading it.", "معاينة التقرير قبل تنزيله."],
    [
      /marks-import/,
      "Upload question marks and review changes before saving.",
      "رفع درجات الأسئلة ومراجعة التغييرات قبل حفظها.",
    ],
    [
      /roster-import/,
      "Review student additions and status changes before saving.",
      "مراجعة إضافة الطلاب وتغييرات الحالات قبل الحفظ.",
    ],
    [
      /roster-template/,
      "Download a sample roster; replace the example student before importing.",
      "تنزيل نموذج قائمة؛ استبدل الطالب التجريبي قبل الاستيراد.",
    ],
    [
      /template=xlsx/,
      "Download a spreadsheet template for this section.",
      "تنزيل نموذج Excel لهذه الشعبة.",
    ],
    [
      /\/marks\//,
      "Save entered marks and recalculate automatic grades.",
      "حفظ الدرجات المدخلة وإعادة حساب التقديرات التلقائية.",
    ],
    [
      /\/grades\//,
      "Save grade selections, including manual overrides or Automatic.",
      "حفظ التقديرات المختارة، اليدوية أو التلقائية.",
    ],
    [
      /workflow\/submit/,
      "Validate and send the course report for approval.",
      "التحقق من تقرير المقرر وإرساله للاعتماد.",
    ],
    [
      /workflow\/approve/,
      "Approve the report and lock its data against editing.",
      "اعتماد التقرير وقفل بياناته لمنع التعديل.",
    ],
    [
      /workflow\/reopen/,
      "Reopen the report for editing and record your reason.",
      "إعادة فتح التقرير للتعديل وتسجيل السبب.",
    ],
    [
      /\/submit\//,
      "Check requirements and submit this section to the coordinator.",
      "فحص المتطلبات وتقديم الشعبة إلى المنسق.",
    ],
    [
      /subjects\/new/,
      "Create a course offering and assign its sections.",
      "إنشاء مقرر دراسي وتعيين شعبه.",
    ],
    [
      /outcomes\/new/,
      "Define a learning outcome and its target.",
      "تعريف مخرج تعلم ونسبته المستهدفة.",
    ],
    [
      /questions\/new/,
      "Add a question, its maximum mark and outcome links.",
      "إضافة سؤال ودرجته القصوى وروابط مخرجاته.",
    ],
    [
      /\/assessment\//,
      "Add the selected assessment type to this section.",
      "إضافة نوع التقييم المختار إلى الشعبة.",
    ],
    [
      /reuse-setup/,
      "Review settings copied from a previous course offering.",
      "مراجعة الإعدادات المنسوخة من طرح سابق للمقرر.",
    ],
    [
      /review-queue/,
      "Open course reports awaiting review.",
      "فتح تقارير المقررات المنتظرة للمراجعة.",
    ],
    [
      /program-map/,
      "View how course outcomes map to program outcomes.",
      "عرض ارتباط مخرجات المقررات بمخرجات البرنامج.",
    ],
    [
      /narratives/,
      "Edit the written sections of the course report.",
      "تحرير الأقسام النصية لتقرير المقرر.",
    ],
    [
      /\/trash\/$/,
      "View courses in the trash and available restore actions.",
      "عرض المقررات في السلة وخيارات استعادتها.",
    ],
  ];
  const tooltip = document.createElement("div");
  tooltip.id = "loms-control-tooltip";
  tooltip.className = "control-tooltip";
  tooltip.setAttribute("role", "tooltip");
  tooltip.hidden = true;
  document.body.append(tooltip);
  let active = null,
    timer;
  const hide = () => {
    clearTimeout(timer);
    if (active) {
      const ids = (active.getAttribute("aria-describedby") || "")
        .split(" ")
        .filter((id) => id && id !== tooltip.id);
      if (ids.length) active.setAttribute("aria-describedby", ids.join(" "));
      else active.removeAttribute("aria-describedby");
    }
    active = null;
    tooltip.hidden = true;
  };
  const show = (control, description) => {
    hide();
    timer = setTimeout(() => {
      if (!control.isConnected) return;
      active = control;
      tooltip.textContent = description;
      tooltip.hidden = false;
      const ids = control.getAttribute("aria-describedby");
      control.setAttribute("aria-describedby", [ids, tooltip.id].filter(Boolean).join(" "));
      const rect = control.getBoundingClientRect(),
        box = tooltip.getBoundingClientRect();
      tooltip.style.left =
        Math.max(
          8,
          Math.min(innerWidth - box.width - 8, rect.left + (rect.width - box.width) / 2),
        ) + "px";
      tooltip.style.top =
        (rect.bottom + box.height + 12 < innerHeight
          ? rect.bottom + 8
          : Math.max(8, rect.top - box.height - 8)) + "px";
    }, 300);
  };
  document
    .querySelectorAll('button, input[type="submit"], a.btn, summary.account-trigger')
    .forEach((control) => {
      const form = control.form;
      const action =
        control.getAttribute("href") || form?.getAttribute("action") || location.pathname;
      const label =
        control.textContent.trim().replace(/\s+/g, " ") ||
        control.value ||
        control.getAttribute("aria-label") ||
        "";
      const match = tips.find(([pattern]) => pattern.test(control.className + " " + action));
      let description =
        control.dataset.tooltip ||
        (match ? t(match[1], match[2]) : t("Action: ", "الإجراء: ") + label);
      if (control.name === "language")
        description = t("Switch the interface to Arabic.", "تغيير لغة الواجهة إلى الإنجليزية.");
      if (form?.querySelector('input[name="action"][value="confirm"]'))
        description = t(
          "Save the changes shown in this preview.",
          "حفظ التغييرات الظاهرة في هذه المعاينة.",
        );
      if (form?.querySelector('input[type="file"]'))
        description = t(
          "Validate the uploaded file and preview its changes.",
          "فحص الملف المرفوع ومعاينة تغييراته.",
        );
      if (/Continue|متابعة العمل/.test(label))
        description = t(
          "Continue at the next relevant step for this class.",
          "متابعة العمل عند الخطوة المناسبة لهذه الشعبة.",
        );
      if (/Cancel|إلغاء/.test(label))
        description = t(
          "Leave without confirming these changes.",
          "المغادرة دون تأكيد هذه التغييرات.",
        );
      if (/استعادة|^Restore/.test(label))
        description = t("Restore this course from the trash.", "استعادة هذا المقرر من السلة.");
      if (/التراجع|Undo/.test(label))
        description = t(
          "Reverse your last eligible trash or restore action.",
          "عكس آخر عملية نقل للسلة أو استعادة قابلة للتراجع.",
        );
      if (/نقل.*السلة|Move.*trash/.test(label))
        description = t(
          "Move the selected draft courses to the recoverable trash.",
          "نقل المقررات المسودة المحددة إلى السلة مع إمكانية الاستعادة.",
        );
      if (!match && /حفظ|Save/.test(label))
        description = t(
          "Validate and save the values entered in this form.",
          "التحقق من القيم المدخلة في هذا النموذج وحفظها.",
        );
      control.addEventListener("pointerenter", (event) => {
        if (event.pointerType !== "touch") show(control, description);
      });
      control.addEventListener("pointerleave", (event) => {
        if (!tooltip.contains(event.relatedTarget)) hide();
      });
      control.addEventListener("focus", () => show(control, description));
      control.addEventListener("blur", hide);
      control.addEventListener("click", hide);
    });
  tooltip.addEventListener("pointerleave", hide);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") hide();
  });
  window.addEventListener("scroll", hide, true);
  window.addEventListener("resize", hide);
})();
