
async function uploadResume() {

    const input = document.getElementById("resumeFile");
    const phoneNumber = document.getElementById("phoneNumber").value.trim();
    const status = document.getElementById("upload-status");

    if (!input.files.length) {
        status.innerText = "Please select a resume.";
        return;
    }

    if (!phoneNumber) {
        status.innerText = "Enter the candidate phone number.";
        return;
    }

    const formData = new FormData();
    formData.append("file", input.files[0]);
    formData.append("phone_number", phoneNumber);

    try {

        const result = await apiRequest(
            "/resumes/upload",
            {
                method: "POST",
                body: formData
            }
        );

        status.innerText = result.candidate_created
            ? `New candidate profile created and resume uploaded: ${result.filename}`
            : `Resume uploaded: ${result.filename}`;

    } catch (error) {

        status.innerText = "Upload failed: " + error.message;

    }
}


async function loadCandidates() {

    const tenantId = document.getElementById("tenantId").value.trim();
    const candidateSelect = document.getElementById("candidateId");
    const status = document.getElementById("upload-status");

    if (!tenantId) {
        status.innerText = "Enter a tenant ID first.";
        return;
    }

    try {

        const candidates = await apiRequest(
            "/candidates/",
            {
                headers: {
                    "X-Tenant-ID": tenantId
                }
            }
        );

        candidateSelect.replaceChildren();

        if (!candidates.length) {
            candidateSelect.add(new Option("No candidates found", ""));
            candidateSelect.disabled = true;
            status.innerText = "No candidates found for this tenant.";
            return;
        }

        candidateSelect.add(new Option("Select a candidate", ""));

        for (const candidate of candidates) {
            const name = `${candidate.first_name} ${candidate.last_name || ""}`.trim();
            candidateSelect.add(
                new Option(`${name} (${candidate.email || "no email"})`, candidate.candidate_id)
            );
        }

        candidateSelect.disabled = false;
        status.innerText = `${candidates.length} candidate(s) loaded.`;

    } catch (error) {

        candidateSelect.replaceChildren(
            new Option("Could not load candidates", "")
        );
        candidateSelect.disabled = true;
        status.innerText = "Could not load candidates: " + error.message;
    }
}
