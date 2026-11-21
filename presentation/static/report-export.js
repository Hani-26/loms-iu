/* Download reports with visible progress and one pending request per link. */
(() => {
  const ar = document.documentElement.lang.startsWith("ar");
  document.addEventListener("click", async (event) => {
    const link = event.target.closest('a[href*="/export/"]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (link.dataset.pending === "true") return;
    link.dataset.pending = "true";
    link.setAttribute("aria-disabled", "true");
    link.setAttribute("aria-busy", "true");
    const status = document.createElement("span");
    status.className = "d-block small my-2";
    status.setAttribute("role", "status");
    status.textContent = ar
      ? "جارٍ تجهيز الملف، يرجى الانتظار…"
      : "Preparing your file, please wait…";
    link.after(status);
    try {
      const response = await fetch(link.href, { credentials: "same-origin" });
      if (response.status === 429) {
        status.textContent = ar
          ? "يجري تجهيز تقرير آخر. يرجى المحاولة مرة أخرى بعد قليل."
          : "Another report is being prepared. Please try again shortly.";
        return;
      }
      if (!response.ok) throw new Error("export");
      const contentType = response.headers.get("Content-Type") || "";
      if (contentType.includes("text/html")) throw new Error("export");
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const download = document.createElement("a");
      const disposition = response.headers.get("Content-Disposition") || "";
      const filename = disposition.match(/filename="([^"]+)"/);
      download.href = url;
      download.download = filename
        ? filename[1]
        : "LOMS-report." + link.href.split("/").filter(Boolean).pop();
      document.body.append(download);
      download.click();
      download.remove();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
      status.textContent = ar ? "تم تجهيز الملف وتنزيله." : "Your file is ready and downloaded.";
    } catch (error) {
      status.textContent = ar
        ? "تعذر تنزيل الملف. حاول مرة أخرى أو أعد تسجيل الدخول."
        : "Download failed. Try again or sign in again.";
    } finally {
      delete link.dataset.pending;
      link.removeAttribute("aria-disabled");
      link.removeAttribute("aria-busy");
    }
  });
  const preview = document.querySelector("iframe[title]");
  if (preview && preview.src.includes("/preview/pdf/")) {
    const status = document.createElement("p");
    status.setAttribute("role", "status");
    status.textContent = ar ? "جارٍ تجهيز معاينة التقرير…" : "Preparing report preview…";
    preview.before(status);
    preview.addEventListener("load", () => {
      status.textContent = ar ? "تم تحميل المعاينة." : "Preview loaded.";
    });
  }
})();
