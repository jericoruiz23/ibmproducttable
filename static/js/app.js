const state = {
    file: null,
    results: [],
    activeRow: null,
    selectedKeys: new Set(),
    selectedRows: new Map(),
    builtRows: []
};

const statusPill = document.getElementById("statusPill");
const fileName = document.getElementById("fileName");
const fileSize = document.getElementById("fileSize");
const fileUpdatedAt = document.getElementById("fileUpdatedAt");
const fileInput = document.getElementById("fileInput");
const fileNameDisplay = document.getElementById("fileNameDisplay");
const uploadMessage = document.getElementById("uploadMessage");
const searchMessage = document.getElementById("searchMessage");
const resultsBody = document.getElementById("resultsBody");
const emptyState = document.getElementById("emptyState");
const selectionBody = document.getElementById("selectionBody");
const selectionEmptyState = document.getElementById("selectionEmptyState");
const buildSelectionButton = document.getElementById("buildSelectionButton");
const copySelectionButton = document.getElementById("copySelectionButton");
const clearSelectionButton = document.getElementById("clearSelectionButton");
const detailModal = document.getElementById("detailModal");
const detailBackdrop = document.getElementById("detailBackdrop");
const detailType = document.getElementById("detailType");
const detailTitle = document.getElementById("detailTitle");
const detailSubtitle = document.getElementById("detailSubtitle");
const detailContent = document.getElementById("detailContent");
const closeModalButton = document.getElementById("closeModalButton");

function updateFileSelection() {
    fileNameDisplay.textContent = fileInput.files.length
        ? fileInput.files[0].name
        : "Ningún archivo seleccionado";
}

function formatSize(bytes) {
    if (!bytes && bytes !== 0) return "-";
    const units = ["B", "KB", "MB"];
    let size = bytes;
    let index = 0;
    while (size >= 1024 && index < units.length - 1) {
        size /= 1024;
        index += 1;
    }
    return `${size.toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

function formatDate(timestamp) {
    if (!timestamp) return "-";
    return new Date(timestamp * 1000).toLocaleString("es-EC");
}

function setMessage(element, type, message) {
    element.className = "banner";
    element.textContent = message || "";
    element.hidden = !message;
    if (type) {
        element.classList.add(type);
    }
}

function updateStatus() {
    if (!state.file) {
        statusPill.className = "status-pill empty";
        statusPill.textContent = "Sin archivo activo";
        fileName.textContent = "No disponible";
        fileSize.textContent = "-";
        fileUpdatedAt.textContent = "-";
        return;
    }

    statusPill.className = "status-pill ready";
    statusPill.textContent = "Archivo listo";
    fileName.textContent = state.file.name;
    fileSize.textContent = formatSize(state.file.size);
    fileUpdatedAt.textContent = formatDate(state.file.updated_at);
}

function createCell(text) {
    const cell = document.createElement("td");
    cell.textContent = text ?? "-";
    return cell;
}

function rowKey(row, index) {
    return `${row.Type || "-"}|${row["Part Number"] || "-"}|${row["Deal Registration Code"] || "-"}|${index}`;
}

function createDetailCard(label, value, full = false) {
    const card = document.createElement("div");
    card.className = `detail-card${full ? " full" : ""}`;

    const title = document.createElement("span");
    title.className = "detail-label";
    title.textContent = label;

    const content = document.createElement("div");
    content.className = "detail-value";
    content.textContent = value ?? "-";

    card.append(title, content);
    return card;
}

function createStatePill(value) {
    const normalized = String(value ?? "-").trim().toUpperCase();
    const pill = document.createElement("span");
    let variant = "neutral";
    if (normalized === "YES") variant = "yes";
    if (normalized === "NO") variant = "no";
    pill.className = `state-pill ${variant}`;
    pill.textContent = normalized || "-";
    return pill;
}

function createIncentiveCard(fields) {
    const card = document.createElement("div");
    card.className = "detail-card incentive-card";

    const title = document.createElement("span");
    title.className = "detail-label";
    title.textContent = "Elegibilidad";

    const list = document.createElement("div");
    list.className = "incentive-list";

    fields.forEach((field) => {
        const item = document.createElement("div");
        item.className = "incentive-item";

        const label = document.createElement("strong");
        label.textContent = field.label;

        item.append(label, createStatePill(field.value));
        list.appendChild(item);
    });

    card.append(title, list);
    return card;
}

function openDetailModal(row) {
    state.activeRow = row;
    detailType.className = `tag ${String(row.Type || "").toLowerCase()}`;
    detailType.textContent = row.Type || "-";
    detailTitle.textContent = `${row["Part Number"] || "-"} - ${row.Description || "-"}`;
    detailSubtitle.textContent = "";

    detailContent.replaceChildren();

    const detailGrid = document.createElement("div");
    detailGrid.className = "detail-grid";
    detailGrid.appendChild(createDetailCard("Deal Code", row["Deal Registration Code"]));
    detailGrid.appendChild(createDetailCard("License Type", row["License Type"]));
    detailGrid.appendChild(createDetailCard("Deal Registration Name", row["Deal Registration Name"]));
    detailGrid.appendChild(createDetailCard("Proficiency Group", row["Proficiency Group"]));
    detailGrid.appendChild(createIncentiveCard(row.DetailFields || []));

    detailContent.appendChild(detailGrid);
    detailModal.hidden = false;
    document.body.style.overflow = "hidden";
}

function closeDetailModal() {
    state.activeRow = null;
    detailModal.hidden = true;
    document.body.style.overflow = "";
}

function renderSelectionTable() {
    selectionBody.replaceChildren();
    const rows = state.builtRows;
    if (!rows.length) {
        selectionEmptyState.style.display = "block";
        return;
    }

    selectionEmptyState.style.display = "none";
    rows.forEach((row) => {
        const tr = document.createElement("tr");
        tr.appendChild(createCell(row["Part Number"]));
        tr.appendChild(createCell(row.Description));
        selectionBody.appendChild(tr);
    });
}

function toggleSelection(key, row, checked) {
    if (checked) {
        state.selectedKeys.add(key);
        state.selectedRows.set(key, row);
    } else {
        state.selectedKeys.delete(key);
        state.selectedRows.delete(key);
    }
}

function renderResults() {
    resultsBody.replaceChildren();
    if (!state.results.length) {
        emptyState.style.display = "block";
        return;
    }

    emptyState.style.display = "none";

    state.results.forEach((row, index) => {
        const key = rowKey(row, index);

        const summaryRow = document.createElement("tr");
        summaryRow.className = "summary-row";

        const selectCell = document.createElement("td");
        selectCell.className = "selection-cell";
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.checked = state.selectedKeys.has(key);
        checkbox.addEventListener("change", (event) => toggleSelection(key, row, event.target.checked));
        selectCell.appendChild(checkbox);
        summaryRow.appendChild(selectCell);

        const typeCell = document.createElement("td");
        const typeTag = document.createElement("span");
        typeTag.className = `tag ${String(row.Type || "").toLowerCase()}`;
        typeTag.textContent = row.Type || "-";
        typeCell.appendChild(typeTag);
        summaryRow.appendChild(typeCell);

        summaryRow.appendChild(createCell(row["Part Number"]));

        const descriptionCell = document.createElement("td");
        descriptionCell.className = "description-cell";
        const descriptionText = document.createElement("div");
        descriptionText.className = "description-text";
        descriptionText.textContent = row.Description || "-";
        descriptionCell.appendChild(descriptionText);
        summaryRow.appendChild(descriptionCell);

        const actionCell = document.createElement("td");
        actionCell.className = "detail-actions";
        const detailButton = document.createElement("button");
        detailButton.type = "button";
        detailButton.className = "icon-button";
        detailButton.textContent = "⋯";
        detailButton.title = "Ver detalle";
        detailButton.setAttribute("aria-label", "Ver detalle");
        detailButton.addEventListener("click", () => openDetailModal(row));
        actionCell.appendChild(detailButton);
        summaryRow.appendChild(actionCell);

        resultsBody.appendChild(summaryRow);
    });
}

async function fetchStatus() {
    const response = await fetch("/api/status");
    const payload = await response.json();
    state.file = payload.file;
    updateStatus();
}

document.getElementById("uploadForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!fileInput.files.length) {
        setMessage(uploadMessage, "error", "Selecciona un archivo Excel.");
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    setMessage(uploadMessage, "", "");

    const response = await fetch("/api/upload", { method: "POST", body: formData });
    const payload = await response.json();

    if (!response.ok) {
        setMessage(uploadMessage, "error", payload.error || "No se pudo cargar el archivo.");
        return;
    }

    state.file = payload.file;
    updateStatus();
    setMessage(uploadMessage, "success", payload.message);
    fileInput.value = "";
    updateFileSelection();
});

document.getElementById("searchForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const query = document.getElementById("searchInput").value.trim();
    if (!query) return;

    setMessage(searchMessage, "", "");

    const response = await fetch("/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query })
    });
    const payload = await response.json();

    if (!response.ok) {
        state.results = [];
        renderResults();
        setMessage(searchMessage, "error", payload.error || "No se pudo buscar.");
        return;
    }

    state.results = payload.results || [];
    state.file = payload.file || state.file;
    updateStatus();
    renderResults();

    if (!state.results.length) {
        setMessage(searchMessage, "error", "No se encontraron resultados.");
    }
});

document.getElementById("clearButton").addEventListener("click", () => {
    state.results = [];
    setMessage(searchMessage, "", "");
    renderResults();
});

copySelectionButton.addEventListener("click", async () => {
    const rows = state.builtRows;
    if (!rows.length) {
        setMessage(searchMessage, "error", "Primero genera la tabla.");
        return;
    }

    const lines = [
        ["Part Number", "Descripción"].join("\t"),
        ...rows.map((row) => [
            row["Part Number"] ?? "-",
            row.Description ?? "-"
        ].join("\t"))
    ];

    await navigator.clipboard.writeText(lines.join("\n"));
    setMessage(searchMessage, "success", "Tabla copiada al portapapeles.");
});

buildSelectionButton.addEventListener("click", () => {
    state.builtRows = Array.from(state.selectedRows.values());
    renderSelectionTable();
    if (!state.builtRows.length) {
        setMessage(searchMessage, "error", "No hay elementos seleccionados para generar la tabla.");
        return;
    }
    setMessage(searchMessage, "success", "Tabla generada correctamente.");
});

clearSelectionButton.addEventListener("click", () => {
    state.selectedKeys.clear();
    state.selectedRows.clear();
    state.builtRows = [];
    renderResults();
    renderSelectionTable();
});

fileInput.addEventListener("change", updateFileSelection);
closeModalButton.addEventListener("click", closeDetailModal);
detailBackdrop.addEventListener("click", closeDetailModal);
document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !detailModal.hidden) {
        closeDetailModal();
    }
});

fetchStatus();
updateFileSelection();
renderResults();
renderSelectionTable();
