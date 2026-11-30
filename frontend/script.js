// Get HTML elements

const investigationInput = document.getElementById("investigation-input");
const investigateButton = document.getElementById("investigate-button");
const externalLookups = document.getElementById("external-lookups");
const chatMessages = document.getElementById("chat-messages");
const chatWelcome = document.querySelector(".chat-welcome");
const newChatButton = document.getElementById("new-chat");
const historyList = document.getElementById("history-list");
let allInvestigations = [];
let showAllHistory = false;
const stopInvestigationButton =
    document.getElementById("stop-investigation");

// Remember the currently active investigation

let activeInvestigationId = null;

// Live investigation monitoring

let progressPollingTimer = null;
let lastTraceId = 0;

function stopProgressPolling() {
    if (progressPollingTimer !== null) {
        clearInterval(progressPollingTimer);
        progressPollingTimer = null;
    }
}

async function stopInvestigation() {

    if (activeInvestigationId === null) {
        return;
    }

    stopInvestigationButton.disabled = true;
    stopInvestigationButton.textContent = "STOPPING...";

    try {

        const response = await fetch(
            `/api/investigations/${activeInvestigationId}/cancel`,
            {
                method: "POST"
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Could not stop investigation.");
        }

        addAssistantMessage(
            "Stop signal sent. Waiting for the agent to stop safely..."
        );

    } catch (error) {

        addAssistantMessage("Stop request failed: " + error.message);

        stopInvestigationButton.disabled = false;
        stopInvestigationButton.textContent = "STOP INVESTIGATION";

    }
}

stopInvestigationButton.addEventListener("click", stopInvestigation);

function resetAgentActivity() {
    stopProgressPolling();
    lastTraceId = 0;

    document.getElementById("agent-activity").replaceChildren();

    document.getElementById("activity-status").textContent = "IDLE";
    document.getElementById("activity-status").className = "";
}

function renderAgentActivity(traces) {
    const container = document.getElementById("agent-activity");

    traces.forEach(function (trace) {

        // Ignore events already displayed
        if (trace.id <= lastTraceId) {
            return;
        }

        lastTraceId = trace.id;

        const eventCard = document.createElement("div");
        eventCard.className = "activity-event";

        if (
            trace.event_type.includes("failed") ||
            trace.event_type.includes("blocked")
        ) {
            eventCard.classList.add(
                trace.event_type.includes("blocked") ? "blocked" : "failed"
            );
        }

        if (trace.event_type.includes("completed")) {
            eventCard.classList.add("completed");
        }

        const heading = document.createElement("strong");
        heading.textContent = trace.event_type
            .replaceAll("_", " ")
            .toUpperCase();

        const message = document.createElement("p");
        message.textContent = trace.message;

        const timestamp = document.createElement("small");
        timestamp.textContent = new Date(
            trace.created_at
        ).toLocaleTimeString();

        eventCard.append(heading, message, timestamp);
        container.appendChild(eventCard);

    });
}

async function checkInvestigationProgress(investigationId) {

    try {

        const response = await fetch(
            `/api/investigations/${investigationId}/progress`
        );

        if (!response.ok) {
            throw new Error("Could not retrieve investigation progress.");
        }

        const data = await response.json();

        renderAgentActivity(data.traces || []);

        const statusElement = document.getElementById("activity-status");

        statusElement.textContent = data.status.toUpperCase();
        statusElement.className = data.status.toLowerCase();

        if (data.status === "completed") {

            stopInvestigationButton.hidden = true;
            stopInvestigationButton.disabled = false;

            stopProgressPolling();

            // Retrieve the completed report
            const reportResponse = await fetch(
                `/api/investigations/${investigationId}`
            );

            if (!reportResponse.ok) {
                throw new Error("Could not retrieve the completed report.");
            }

            const savedData = await reportResponse.json();

            if (savedData.report) {
                displayReport(savedData.report);
            }

            addAssistantMessage(
                "Investigation completed. The report and execution trace are available."
            );

            loadHistory();

            investigateButton.disabled = false;
        }

        else if (data.status === "failed") {

            stopInvestigationButton.hidden = true;
            stopInvestigationButton.disabled = false;

            stopProgressPolling();

            addAssistantMessage(
                "The investigation failed. Check the Agent Activity panel for details."
            );

            investigateButton.disabled = false;
        }

        else if (data.status === "cancelled") {

    stopProgressPolling();

    stopInvestigationButton.hidden = true;
    stopInvestigationButton.disabled = false;
    stopInvestigationButton.textContent = "STOP INVESTIGATION";

    addAssistantMessage(
        "Investigation stopped. The available findings have been saved."
    );

    investigateButton.disabled = false;

    loadHistory();
}

    } catch (error) {

        console.error("Progress monitoring error:", error);

    }
}

function startProgressPolling(investigationId) {

    stopProgressPolling();

    checkInvestigationProgress(investigationId);

    progressPollingTimer = setInterval(function () {
        checkInvestigationProgress(investigationId);
    }, 1500);
}


// Send a message when the button is clicked

investigateButton.addEventListener("click", sendMessage);


// Main chat function

async function sendMessage() {

    const userInput = investigationInput.value.trim();

    if (userInput === "") {
        return;
    }

    // Hide welcome section

    chatWelcome.style.display = "none";

    // Display user message

    addUserMessage(userInput);

    // Clear input

    investigationInput.value = "";

    // Disable button while processing

    investigateButton.disabled = true;

    // Show loading message

    const loadingMessage = addAssistantMessage(
        activeInvestigationId === null
            ? "I'm investigating your content and gathering evidence..."
            : "I'm examining your follow-up question..."
    );

    try {

        let response;

        // FIRST MESSAGE: Start a new investigation

        if (activeInvestigationId === null) {

        response = await fetch("/api/investigations/start", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({

                input_text: userInput,

                allow_external_lookups: externalLookups.checked

            })

        });

        }

        // LATER MESSAGES: Ask about the active investigation

        else {

            response = await fetch(
                `/api/investigations/${activeInvestigationId}/chat`,
                {

                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        question: userInput
                    })

                }
            );

        }


        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Something went wrong.");
        }

        // Remove loading message

        loadingMessage.remove();


        // Handle the first investigation response

        if (activeInvestigationId === null) {
            activeInvestigationId = data.investigation_id;
            console.log("START API RESPONSE:", data);
            stopInvestigationButton.hidden = false;
            stopInvestigationButton.disabled = false;
            stopInvestigationButton.textContent = "STOP INVESTIGATION";

            document.getElementById("activity-status").textContent = "RUNNING";
            document.getElementById("activity-status").className = "running";

            addAssistantMessage(
                "Investigation #" + activeInvestigationId +
                " started. Monitoring agent execution..."
            );

            startProgressPolling(activeInvestigationId);

            loadHistory();

            console.log(
                "Investigation started:",
                activeInvestigationId
            );

        }

        // Handle follow-up response

        else {

            addAssistantMessage(data.answer);

            console.log(
                "Follow-up completed:",
                data
            );

        }

    } catch (error) {

        loadingMessage.remove();

        addAssistantMessage(
            "I encountered an error: " + error.message
        );

        console.error(error);

    } finally {

    // Follow-up requests can finish normally.
    // New investigations remain disabled while polling.

    if (activeInvestigationId !== null && progressPollingTimer !== null) {
        investigateButton.disabled = true;
    } else {
        investigateButton.disabled = false;
    }

}

}


// Display a user message

function addUserMessage(message) {

    const messageContainer = document.createElement("div");

    messageContainer.className = "user-message";

    const paragraph = document.createElement("p");

    paragraph.textContent = message;

    messageContainer.appendChild(paragraph);

    chatMessages.appendChild(messageContainer);

}


// Display a basic assistant message

function addAssistantMessage(message) {

    const messageContainer = document.createElement("div");

    messageContainer.className = "assistant-message";

    const heading = document.createElement("strong");

    heading.textContent = "SENTINELFLOW";

    const paragraph = document.createElement("p");

    paragraph.textContent = message;

    messageContainer.append(heading, paragraph);

    chatMessages.appendChild(messageContainer);

    return messageContainer;

}


// Display investigation report

function displayReport(report) {

    const messageContainer = document.createElement("div");

    messageContainer.className = "assistant-message";

    const heading = document.createElement("strong");

    heading.textContent = "SENTINELFLOW";

    messageContainer.appendChild(heading);


    // Investigation ID

    const title = document.createElement("h3");

    title.textContent = "Investigation #" + report.investigation_id;

    messageContainer.appendChild(title);


   // Risk level

    const risk = document.createElement("p");

    risk.textContent = "Risk Level: " + report.risk_level.toUpperCase();

    risk.className = "risk-" + report.risk_level;

    messageContainer.appendChild(risk);


    // Risk score

    const score = document.createElement("p");

  const riskScore = typeof report.risk_score === "number"
    ? report.risk_score
    : null;

score.textContent = riskScore !== null
    ? "Risk Score: " + riskScore + "/100"
    : "Risk Score: Unavailable";

    score.className = "risk-score";

    messageContainer.appendChild(score);


    // Summary

    addReportSection(
        messageContainer,
        "Summary",
        report.summary
    );


    // Findings

    addReportSection(
        messageContainer,
        "Detected Indicators",
        report.findings.map(function (finding) {

            return finding.type.replaceAll("_", " ") +
                ": " + finding.description;

        })
    );


    // Recommendations

    addReportSection(
        messageContainer,
        "Recommendations",
        report.recommendations
    );


    // Limitations

    addReportSection(
        messageContainer,
        "Limitations",
        report.limitations
    );


    // Update Threat Assessment panel

    const riskScorePanel = document.getElementById("risk-score");
    const riskLevelPanel = document.getElementById("risk-level");
    const summaryPanel = document.getElementById("result-summary");

    // Risk score
    riskScorePanel.textContent =
        typeof report.risk_score === "number"
            ? report.risk_score + "/100"
            : "Unavailable";

    // Risk level
    riskLevelPanel.textContent =
        report.risk_level.toUpperCase();

    riskLevelPanel.className =
        "risk-" + report.risk_level.toLowerCase();

    // Summary
    summaryPanel.textContent =
        report.summary || "No summary available.";

        
    // Findings
    const findingsPanel = document.getElementById("result-findings");

    findingsPanel.replaceChildren();

    if (report.findings && report.findings.length > 0) {

        report.findings.forEach(function (finding) {

            const item = document.createElement("li");

            item.textContent =
                finding.type.replaceAll("_", " ") +
                ": " + finding.description;

            findingsPanel.appendChild(item);

        });

    } else {

        const item = document.createElement("li");

        item.textContent = "No suspicious indicators detected.";

        findingsPanel.appendChild(item);

    }



// Threat Intelligence
const threatPanel =
    document.getElementById("result-threat-intelligence");

threatPanel.replaceChildren();

const threatData = report.threat_intelligence || [];

if (threatData.length > 0) {

    threatData.forEach(function (item) {

        const card = document.createElement("div");
        card.className = "threat-card";

        const heading = document.createElement("h4");
        heading.textContent = item.provider || "Threat Intelligence";

        card.appendChild(heading);

        function addDetail(label, value) {
            const line = document.createElement("p");
            line.textContent = label + ": " + value;
            card.appendChild(line);
        }

        addDetail("Status", item.status || "Unavailable");

        if (item.provider === "VirusTotal") {

            const stats = item.analysis_stats || {};

            addDetail(
                "Classification",
                item.classification || "Unavailable"
            );

            addDetail("Hostname", item.hostname || "Unavailable");

            addDetail(
                "Malicious detections",
                stats.malicious ?? "Unavailable"
            );

            addDetail(
                "Suspicious detections",
                stats.suspicious ?? "Unavailable"
            );

            addDetail(
                "Harmless detections",
                stats.harmless ?? "Unavailable"
            );

            addDetail(
                "Undetected",
                stats.undetected ?? "Unavailable"
            );

            addDetail(
                "Reputation",
                item.reputation ?? "Unavailable"
            );

            const analysisDate = item.last_analysis_date
                ? new Date(item.last_analysis_date * 1000).toLocaleString()
                : "Unavailable";

            addDetail("Last analysis", analysisDate);

            if (item.classification === "no_detections") {
                addDetail(
                    "Explanation",
                    "No malicious or suspicious detections were reported. This does not guarantee safety."
                );
            }

        } else if (item.provider === "URLhaus") {

            addDetail(
                "Classification",
                item.classification || "Unavailable"
            );

            addDetail("Hostname", item.hostname || "Unavailable");

            addDetail("Threat", item.threat || "Unavailable");

            addDetail(
                "URL status",
                item.url_status || "Unavailable"
            );

            addDetail(
                "Date added",
                item.date_added || "Unavailable"
            );

            addDetail(
                "Tags",
                Array.isArray(item.tags) && item.tags.length > 0
                    ? item.tags.join(", ")
                    : "None reported"
            );

            if (item.status === "not_found") {
                addDetail(
                    "Explanation",
                    "This URL was not found in the URLhaus database. This does not guarantee safety."
                );
            }

            if (item.reference) {
                addDetail("Reference", item.reference);
            }
        }

        threatPanel.appendChild(card);

    });

} else {

    const emptyMessage = document.createElement("p");

    emptyMessage.className = "empty-state";

    emptyMessage.textContent =
        "No external threat intelligence results are available for this investigation.";

    threatPanel.appendChild(emptyMessage);
}



    // Recommendations
    const recommendationsPanel =
        document.getElementById("result-recommendations");

    recommendationsPanel.replaceChildren();

    if (report.recommendations && report.recommendations.length > 0) {

        report.recommendations.forEach(function (recommendation) {

            const item = document.createElement("li");

            item.textContent = recommendation;

            recommendationsPanel.appendChild(item);

        });

    } else {

        const item = document.createElement("li");

        item.textContent = "No recommendations available.";

        recommendationsPanel.appendChild(item);

    }


    chatMessages.appendChild(messageContainer);

}


// Add a section to the investigation report

function addReportSection(container, titleText, content) {

    const heading = document.createElement("h3");

    heading.textContent = titleText;

    container.appendChild(heading);


    if (Array.isArray(content)) {

        const list = document.createElement("ul");

        content.forEach(function (item) {

            const listItem = document.createElement("li");

            listItem.textContent = item;

            list.appendChild(listItem);

        });

        container.appendChild(list);

    } else {

        const paragraph = document.createElement("p");

        paragraph.textContent = content;

        container.appendChild(paragraph);

    }

}


// Start a completely new investigation

newChatButton.addEventListener("click", function () {

    // Forget the currently active investigation ID

    activeInvestigationId = null;

    switchPage("investigate");

    // Clear previous messages

    chatMessages.replaceChildren();

    // Show welcome section again

    chatWelcome.style.display = "block";

    investigationInput.value = "";

    externalLookups.checked = false;

    addAssistantMessage(
        "Hello! I'm ready for a new cybersecurity investigation."
    );

});


// Enter sends; Shift + Enter creates a new line

investigationInput.addEventListener("keydown", function (event) {

    if (event.key === "Enter" && !event.shiftKey) {

        event.preventDefault();

        if (!investigateButton.disabled) {
            sendMessage();
        }

    }

});


function renderHistory() {

    historyList.replaceChildren();

    if (allInvestigations.length === 0) {

        const emptyMessage = document.createElement("p");

        emptyMessage.textContent = "No investigations yet.";

        historyList.appendChild(emptyMessage);

        return;
    }

    // Decide how many investigations to display

    const visibleInvestigations = showAllHistory
        ? allInvestigations
        : allInvestigations.slice(0, 10);


    // Create history entries

    visibleInvestigations.forEach(function (item) {

        const historyButton = document.createElement("button");

        historyButton.className = "history-item";

        const preview = item.input_text.length > 35
            ? item.input_text.slice(0, 35) + "..."
            : item.input_text;

        historyButton.textContent =
            "#" + item.id + " — " + preview;

        historyButton.addEventListener("click", function () {
            console.log("Clicked history ID:", item.id);
            loadSavedInvestigation(item.id);
        });

        historyList.appendChild(historyButton);

    });


    // Add View all / Show less button

    if (allInvestigations.length > 10) {

        const toggleButton = document.createElement("button");

        toggleButton.className = "history-item history-toggle";

        toggleButton.textContent = showAllHistory
            ? "Show less ↑"
            : "View all (" + allInvestigations.length + ") ↓";

        toggleButton.addEventListener("click", function () {

            showAllHistory = !showAllHistory;

            renderHistory();

        });

        historyList.appendChild(toggleButton);

    }

}

// Display investigations on the History page

function renderFullHistory() {

    const fullHistory = document.getElementById("history-full-list");

    fullHistory.replaceChildren();

    if (allInvestigations.length === 0) {

        const emptyMessage = document.createElement("p");

        emptyMessage.className = "empty-state";
        emptyMessage.textContent = "No investigations have been saved yet.";

        fullHistory.appendChild(emptyMessage);

        return;
    }

    allInvestigations.forEach(function (item) {

        const historyButton = document.createElement("button");

        historyButton.className = "history-item";

        historyButton.textContent =
            "#" + item.id + " — " + item.input_text;

        historyButton.addEventListener("click", function () {

            loadSavedInvestigation(item.id);

            switchPage("investigate");

        });

        fullHistory.appendChild(historyButton);

    });

}

// UPDATE OVERVIEW STATISTICS


async function updateOverview() {

    try {

        const response = await fetch("/api/investigations");

        if (!response.ok) {
            throw new Error("Could not load overview statistics.");
        }

        const data = await response.json();
        const investigations = data.investigations;

        const total = investigations.length;
        document.getElementById("stat-total").textContent = total;

        const toolsResponse = await fetch("/api/tools");

        if (toolsResponse.ok) {
        const toolsData = await toolsResponse.json();

            document.getElementById("stat-tools").textContent =
            toolsData.count;
        }

        let highRiskCount = 0;
        let totalRiskScore = 0;
        let completedReports = 0;
        const recentItems = [];

        for (const item of investigations) {

            const reportResponse = await fetch(
                `/api/investigations/${item.id}`
            );

            if (!reportResponse.ok) {
                continue;
            }

            const savedData = await reportResponse.json();

            recentItems.push({
                ...item,
                report: savedData.report || null
            });

            if (savedData.report) {

                const report = savedData.report;

                if (report.risk_level === "high") {
                    highRiskCount++;
                }

                if (typeof report.risk_score === "number") {
                    totalRiskScore += report.risk_score;
                    completedReports++;
                }

            }

        }

        renderOverviewRecent(recentItems);

        const averageRisk = completedReports > 0
            ? Math.round(totalRiskScore / completedReports)
            : 0;

        document.getElementById("stat-high").textContent =
            highRiskCount;

        document.getElementById("stat-average").textContent =
            averageRisk + "/100";

    } catch (error) {

        console.error("Overview error:", error);

    }

    updateSystemInformation();
}


async function updateSystemInformation() {

    try {
        const response = await fetch("/api/health");

        if (!response.ok) {
            throw new Error("Health check failed");
        }

        const data = await response.json();

        document.getElementById("backend-status").textContent =
            data.status === "online" ? "Online" : "Offline";

        document.getElementById("ai-status").textContent =
            data.ai === "configured" ? "Configured" : "Not Configured";

        document.getElementById("database-status").textContent =
            data.database === "online" ? "Online" : "Offline";

    } catch (error) {

        document.getElementById("backend-status").textContent = "Offline";
        document.getElementById("ai-status").textContent = "Unknown";
        document.getElementById("database-status").textContent = "Unknown";

    }
}


function renderOverviewRecent(items) {

    const container = document.getElementById("overview-recent");

    container.replaceChildren();

    if (items.length === 0) {

        const emptyMessage = document.createElement("p");

        emptyMessage.className = "empty-state";
        emptyMessage.textContent = "No investigations yet.";

        container.appendChild(emptyMessage);

        return;
    }

    // Show the latest five investigations
    items.slice(0, 5).forEach(function (item) {

        const card = document.createElement("button");

        card.className = "overview-investigation-item";

        const title = document.createElement("strong");

        title.textContent = "Investigation #" + item.id;

        const input = document.createElement("p");

        input.textContent = item.input_text.length > 45
            ? item.input_text.slice(0, 45) + "..."
            : item.input_text;

        const risk = document.createElement("span");

        risk.textContent = item.report
            ? item.report.risk_level.toUpperCase()
            : "REPORT UNAVAILABLE";

        risk.className = item.report
            ? "risk-" + item.report.risk_level
            : "";

        const date = document.createElement("small");

        date.textContent = new Date(item.created_at).toLocaleString();

        card.append(title, input, risk, date);

        card.addEventListener("click", function () {
            loadSavedInvestigation(item.id);
        });

        container.appendChild(card);

    });

}



async function loadAnalytics() {

    try {

        // Get all saved investigations
        const response = await fetch("/api/investigations");

        if (!response.ok) {
            throw new Error("Could not load analytics data.");
        }

        const data = await response.json();
        const investigations = data.investigations;

        let highRiskCount = 0;
        let totalRiskScore = 0;
        let completedReports = 0;

        let riskCounts = {
            low: 0,
            medium: 0,
            high: 0,
            critical: 0
        };

        for (const item of investigations) {

            const reportResponse = await fetch(
                `/api/investigations/${item.id}`
            );

            if (!reportResponse.ok) {
                continue;
            }

            const savedData = await reportResponse.json();
            const report = savedData.report;

            if (!report) {
                continue;
            }

            const riskLevel = report.risk_level.toLowerCase();

            if (riskCounts.hasOwnProperty(riskLevel)) {
                riskCounts[riskLevel]++;
        }

            if (report.status === "completed") {
                completedReports++;
            }

            if (
                report.risk_level === "high" ||
                report.risk_level === "critical"
            ) {
                highRiskCount++;
            }

            if (typeof report.risk_score === "number") {
                totalRiskScore += report.risk_score;
            }

        }

        const averageRisk = completedReports > 0
            ? Math.round(totalRiskScore / completedReports)
            : 0;

        // Update analytics cards

        document.getElementById("analytics-total").textContent =
            data.count;

        document.getElementById("analytics-high").textContent =
            highRiskCount;

        document.getElementById("analytics-average").textContent =
            averageRisk + "/100";

            const distribution = document.getElementById("risk-distribution");

distribution.replaceChildren();

const totalReports = Object.values(riskCounts).reduce(
    (total, count) => total + count,
    0
);

if (totalReports === 0) {

    distribution.textContent = "No risk data available.";

} else {

    Object.entries(riskCounts).forEach(function ([level, count]) {

        const percentage = (count / totalReports) * 100;

        const row = document.createElement("div");
        row.className = "risk-distribution-row";

        const label = document.createElement("div");
        label.className = "risk-distribution-label";

        const name = document.createElement("span");
        name.textContent = level.toUpperCase();

        const value = document.createElement("strong");
        value.textContent = count;

        label.append(name, value);

        const track = document.createElement("div");
        track.className = "risk-bar-track";

        const bar = document.createElement("div");
        bar.className = "risk-bar risk-bar-" + level;

        bar.style.width = percentage + "%";

        track.appendChild(bar);

        row.append(label, track);

        distribution.appendChild(row);

    });

}

    } catch (error) {

        console.error("Analytics error:", error);

    }

}




// Fetch saved investigations from backend

async function loadHistory() {

    try {

        const response = await fetch("/api/investigations");

        if (!response.ok) {
            throw new Error("Could not load history.");
        }

        const data = await response.json();

        allInvestigations = data.investigations;

        renderHistory();

        renderFullHistory();

        updateOverview();

    } catch (error) {

        console.error("History error:", error);

    }

}



// Open a saved investigation



async function loadSavedInvestigation(id) {

    try {

        const response = await fetch(
            `/api/investigations/${id}`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Could not open investigation.");
        }

        if (!data.report) {
            throw new Error("This investigation does not have a completed report yet.");
        }

        activeInvestigationId = data.id;
stopInvestigationButton.hidden = true;
stopInvestigationButton.disabled = false;
stopInvestigationButton.textContent = "STOP INVESTIGATION";

console.log("STOP BUTTON SHOWN:", activeInvestigationId);

        // Open the investigation workspace.
        switchPage("investigate");

        chatMessages.replaceChildren();

        chatWelcome.style.display = "none";

        // Display original investigation.
        addUserMessage(data.input_text);

        // Display saved report.
        displayReport(data.report);

        // Restore previous conversation.
        const messages = Array.isArray(data.messages)
            ? data.messages
            : [];

        messages.forEach(message => {

            if (message.role === "user") {
                addUserMessage(message.content);
            }

            else if (message.role === "assistant") {
                addAssistantMessage(message.content);
            }

        });

        investigationInput.value = "";

    } catch (error) {

        console.error("Could not load investigation:", error);
        addAssistantMessage(error.message);

    }

}





// Connect navigation buttons

// PAGE NAVIGATION

const pageTitles = {
    overview: "Overview",
    investigate: "Investigate",
    history: "Investigations",
    analytics: "Analytics",
    settings: "Settings"
};

const pageButtons = document.querySelectorAll("[data-page]");

function switchPage(pageName) {

    document.querySelectorAll(".page").forEach(function (page) {
        page.classList.remove("active");
    });

    const selectedPage = document.getElementById(pageName + "-page");

    if (!selectedPage) {
        console.error("Page not found:", pageName);
        return;
    }

    selectedPage.classList.add("active");

    document.getElementById("page-title").textContent =
        pageTitles[pageName];

    document.querySelectorAll(".sidebar-item").forEach(function (button) {
        button.classList.toggle(
            "active",
            button.dataset.page === pageName
        );
    });

    if (pageName === "history") {
        loadHistory();
    }

    if (pageName === "analytics") {
        loadAnalytics();
    }
}

pageButtons.forEach(function (button) {
    button.addEventListener("click", function () {
        switchPage(button.dataset.page);
    });
});

// Load saved investigations when SentinelFlow starts

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", loadHistory);
} else {
    loadHistory();
}