// Wait for the DOM to be fully loaded
document.addEventListener("DOMContentLoaded", function() {

    // Get references to all the HTML elements
    const analysisForm = document.getElementById("analysis-form");
    const loadingDiv = document.getElementById("loading");
    const resultsDiv = document.getElementById("results");
    const errorDiv = document.getElementById("error");
    const analyzeButton = document.getElementById("analyze-button");

    // Listen for the form submission
    analysisForm.addEventListener("submit", function(event) {
        // Prevent the default form submission (which reloads the page)
        event.preventDefault();

        // --- 1. Show loading, hide old results/errors ---
        loadingDiv.style.display = "block";
        resultsDiv.style.display = "none";
        errorDiv.style.display = "none";
        analyzeButton.disabled = true;
        analyzeButton.textContent = "Analyzing...";

        // --- 2. Prepare data for sending ---
        // FormData is perfect for sending files and form fields
        const formData = new FormData(analysisForm);

        // --- 3. Send the data to the Flask backend ---
        fetch("/analyze", {
            method: "POST",
            body: formData,
        })
        .then(response => response.json()) // Parse the JSON response
        .then(data => {
            // --- 4. Handle the response ---
            loadingDiv.style.display = "none";
            analyzeButton.disabled = false;
            analyzeButton.textContent = "Analyze My Match";

            if (data.success) {
                // We got a good result!
                displayResults(data);
            } else {
                // The server reported an error
                displayError(data.error);
            }
        })
        .catch(error => {
            // --- 5. Handle network errors ---
            loadingDiv.style.display = "none";
            analyzeButton.disabled = false;
            analyzeButton.textContent = "Analyze My Match";
            displayError("A network error occurred. Please try again.");
            console.error("Fetch Error:", error);
        });
    });

    // Helper function to show results
    function displayResults(data) {
        document.getElementById("ats-score").textContent = `${data.ats_score}%`;

        const haveList = document.getElementById("skills-have");
        const neededList = document.getElementById("skills-needed");

        // Clear old lists
        haveList.innerHTML = "";
        neededList.innerHTML = "";

        // Populate "Skills You Have"
        if (data.skills_have.length > 0) {
            data.skills_have.forEach(skill => {
                const li = document.createElement("li");
                li.textContent = skill;
                haveList.appendChild(li);
            });
        } else {
            haveList.innerHTML = "<li>No matching skills found.</li>";
        }

        // Populate "Skills to Improve"
        if (data.skills_needed.length > 0) {
            data.skills_needed.forEach(skill => {
                const li = document.createElement("li");
                li.textContent = skill;
                neededList.appendChild(li);
            });
        } else {
            neededList.innerHTML = "<li>No missing skills identified. Looks good!</li>";
        }

        resultsDiv.style.display = "block";
    }

    // Helper function to show errors
    function displayError(errorMessage) {
        errorDiv.textContent = `Error: ${errorMessage}`;
        errorDiv.style.display = "block";
    }
});