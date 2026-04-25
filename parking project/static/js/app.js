function printSection(sectionId) {
    const section = typeof sectionId === "string" ? document.getElementById(sectionId) : null;
    if (!section) {
        window.print();
        return;
    }

    const printWindow = window.open("", "_blank", "width=1000,height=700");
    const styles = Array.from(document.querySelectorAll("link[rel='stylesheet'], style"))
        .map((node) => node.outerHTML)
        .join("");

    printWindow.document.write(`
        <html>
            <head>
                <title>Parking Management Print</title>
                ${styles}
            </head>
            <body>
                <div class="page-shell">
                    <div class="table-card">
                        ${section.innerHTML}
                    </div>
                </div>
            </body>
        </html>
    `);
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
}

function saveAsPdf() {
    window.print();
}

document.addEventListener("DOMContentLoaded", () => {
    const toggles = document.querySelectorAll(".fetch-toggle");
    const panels = document.querySelectorAll(".fetch-panel");

    toggles.forEach((button) => {
        button.addEventListener("click", () => {
            const target = button.dataset.target;
            toggles.forEach((item) => item.classList.remove("active"));
            panels.forEach((panel) => panel.classList.remove("active"));
            button.classList.add("active");
            document.getElementById(target)?.classList.add("active");
        });
    });

    document.querySelectorAll("[data-preview-target]").forEach((input) => {
        input.addEventListener("change", (event) => {
            const file = event.target.files?.[0];
            const preview = document.getElementById(input.dataset.previewTarget);
            if (!file || !preview) {
                return;
            }

            const reader = new FileReader();
            reader.onload = (readerEvent) => {
                preview.src = readerEvent.target?.result || "";
                preview.classList.add("visible");
            };
            reader.readAsDataURL(file);
        });
    });
});
