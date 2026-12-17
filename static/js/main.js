document.addEventListener("DOMContentLoaded", () => {
  const menuButton = document.getElementById("menuButton");
  const sidebar = document.getElementById("sidebar");
  if (menuButton && sidebar) {
    menuButton.addEventListener("click", () => sidebar.classList.toggle("sidebar-open"));
    document.addEventListener("click", (event) => {
      if (window.innerWidth <= 860 && sidebar.classList.contains("sidebar-open")
        && !sidebar.contains(event.target) && !menuButton.contains(event.target)) {
        sidebar.classList.remove("sidebar-open");
      }
    });
  }

  const fileInput = document.getElementById("videoInput");
  const selectedFile = document.getElementById("selectedFile");
  const dropzone = document.getElementById("dropzone");
  const uploadForm = document.getElementById("uploadForm");
  const uploadButton = document.getElementById("uploadButton");
  const uploadProgress = document.getElementById("uploadProgress");
  const uploadProgressBar = document.getElementById("uploadProgressBar");
  const uploadProgressText = document.getElementById("uploadProgressText");
  const compressVideoInput = document.getElementById("compressVideoInput");
  if (fileInput && selectedFile && dropzone) {
    const showFile = (file) => {
      if (!file) return;
      selectedFile.hidden = false;
      selectedFile.innerHTML = `<span class="selected-file-icon">▣</span><span><strong></strong><small></small></span>`;
      selectedFile.querySelector("strong").textContent = file.name;
      selectedFile.querySelector("small").textContent = `${(file.size / (1024 * 1024)).toFixed(1)} MB`;
      dropzone.classList.add("file-selected");
    };
    fileInput.addEventListener("change", () => showFile(fileInput.files[0]));
    ["dragenter", "dragover"].forEach((eventName) => dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.add("drag-over");
    }));
    ["dragleave", "drop"].forEach((eventName) => dropzone.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.remove("drag-over");
    }));
    dropzone.addEventListener("drop", (event) => {
      if (!event.dataTransfer.files.length) return;
      fileInput.files = event.dataTransfer.files;
      showFile(fileInput.files[0]);
    });
  }
  if (uploadForm && uploadButton && uploadProgress && uploadProgressBar && uploadProgressText && fileInput) {
    uploadForm.addEventListener("submit", (event) => {
      event.preventDefault();
      uploadButton.disabled = true;
      uploadProgress.hidden = false;
      uploadProgressText.textContent = "Starting upload…";
      const selectedFile = fileInput.files[0];
      uploadButton.textContent = compressVideoInput && compressVideoInput.checked
        ? "Preparing video…"
        : "Uploading video…";

      const upload = async () => {
        let videoFile = selectedFile;
        if (compressVideoInput && compressVideoInput.checked && selectedFile.size > 20 * 1024 * 1024) {
          uploadProgressText.textContent = "Compressing video on this device…";
          try {
            const compressedFile = await createCompressedVideo(selectedFile, (percentage) => {
              uploadProgressBar.value = percentage;
              uploadProgressText.textContent = `Compressing video… ${percentage}%`;
            });
            if (compressedFile && compressedFile.size < selectedFile.size) {
              videoFile = compressedFile;
              uploadProgressText.textContent =
                `Compressed to ${(videoFile.size / (1024 * 1024)).toFixed(1)} MB; starting upload…`;
            } else if (!compressedFile) {
              uploadProgressText.textContent = "Compression is not supported here; uploading the original…";
            } else {
              uploadProgressText.textContent = "Compression was not smaller; uploading the original…";
            }
          } catch (error) {
            uploadButton.disabled = false;
            uploadButton.textContent = "Upload video";
            uploadProgressText.textContent = `Compression failed: ${error.message}`;
            return;
          }
        }

        uploadProgressBar.value = 0;
        uploadButton.textContent = "Uploading video…";
        const formData = new FormData(uploadForm);
        formData.delete("video");
        formData.append("video", videoFile, videoFile.name);
        const request = new XMLHttpRequest();
        const startedAt = Date.now();
        request.upload.addEventListener("progress", (progressEvent) => {
          if (!progressEvent.lengthComputable) {
            uploadProgressText.textContent = "Uploading video…";
            return;
          }
          const percentage = Math.round(progressEvent.loaded / progressEvent.total * 100);
          uploadProgressBar.value = percentage;
          if (progressEvent.loaded >= progressEvent.total) {
            uploadProgressText.textContent = "Transfer sent; validating video…";
            return;
          }
          const elapsedSeconds = Math.max((Date.now() - startedAt) / 1000, 0.1);
          const bytesPerSecond = progressEvent.loaded / elapsedSeconds;
          if (bytesPerSecond <= 0) {
            uploadProgressText.textContent = `${percentage}% uploaded`;
            return;
          }
          const secondsRemaining = Math.ceil((progressEvent.total - progressEvent.loaded) / bytesPerSecond);
          const remainingText = secondsRemaining < 60
            ? `${secondsRemaining}s remaining`
            : `${Math.floor(secondsRemaining / 60)}m ${secondsRemaining % 60}s remaining`;
          uploadProgressText.textContent = `${percentage}% · ${remainingText}`;
        });
        request.addEventListener("load", () => {
          if (request.status >= 200 && request.status < 400) {
            window.location.assign(request.responseURL || window.location.href);
            return;
          }
          uploadButton.disabled = false;
          uploadButton.textContent = "Upload video";
          uploadProgressText.textContent = "Upload failed. Please try again.";
        });
        request.addEventListener("error", () => {
          uploadButton.disabled = false;
          uploadButton.textContent = "Upload video";
          uploadProgressText.textContent = "Network error during upload. Please try again.";
        });
        request.addEventListener("abort", () => {
          uploadButton.disabled = false;
          uploadButton.textContent = "Upload video";
          uploadProgressText.textContent = "Upload canceled.";
        });
        request.open("POST", uploadForm.action);
        request.send(formData);
      };

      upload();
    });
  }
  document.querySelectorAll("[data-processing-form]").forEach((form) => {
    form.addEventListener("submit", () => {
      const button = form.querySelector("button");
      if (button) {
        button.disabled = true;
        button.innerHTML = '<span class="spinner spinner-small"></span> Processing…';
      }
    });
  });

  initializeLiveMonitoring();
  initializeAnalytics();
});

async function createCompressedVideo(file, reportProgress) {
  if (!window.MediaRecorder || !window.AudioContext) return null;

  const video = document.createElement("video");
  const sourceUrl = URL.createObjectURL(file);
  video.preload = "auto";
  video.playsInline = true;
  video.muted = true;
  video.src = sourceUrl;

  let audioContext;
  let sourceStream;
  let recorder;
  let recording;
  let animationFrame;

  try {
    audioContext = new AudioContext();
    const audioSource = audioContext.createMediaElementSource(video);
    const audioDestination = audioContext.createMediaStreamDestination();
    audioSource.connect(audioDestination);
    const audioReady = audioContext.resume();

    await new Promise((resolve, reject) => {
      video.addEventListener("loadedmetadata", resolve, { once: true });
      video.addEventListener("error", () => reject(new Error("The video could not be decoded in this browser.")), { once: true });
    });
    if (!Number.isFinite(video.duration) || video.duration <= 0) {
      throw new Error("The video duration could not be read.");
    }

    sourceStream = video.captureStream
      ? video.captureStream()
      : video.mozCaptureStream
        ? video.mozCaptureStream()
        : null;
    if (!sourceStream || sourceStream.getVideoTracks().length === 0) return null;

    const mimeType = [
      "video/webm;codecs=vp9,opus",
      "video/webm;codecs=vp8,opus",
      "video/webm",
    ].find((type) => MediaRecorder.isTypeSupported(type));
    if (!mimeType) return null;

    const outputStream = new MediaStream(sourceStream.getVideoTracks());
    audioDestination.stream.getAudioTracks().forEach((track) => outputStream.addTrack(track));
    await audioReady;

    const sourceBitrate = file.size * 8 / video.duration;
    const targetBitrate = Math.max(300000, Math.min(2500000, Math.round(sourceBitrate * 0.65)));
    recorder = new MediaRecorder(outputStream, {
      mimeType,
      videoBitsPerSecond: targetBitrate,
      audioBitsPerSecond: 96000,
    });
    const chunks = [];
    recording = new Promise((resolve, reject) => {
      recorder.addEventListener("dataavailable", (event) => {
        if (event.data.size > 0) chunks.push(event.data);
      });
      recorder.addEventListener("error", () => reject(new Error("The browser could not encode this video.")), { once: true });
      recorder.addEventListener("stop", () => {
        resolve(new Blob(chunks, { type: recorder.mimeType || mimeType }));
      }, { once: true });
    });
    recording.catch(() => {});
    const recorderFailed = new Promise((resolve, reject) => {
      recorder.addEventListener("error", () => reject(new Error("The browser could not encode this video.")), { once: true });
    });
    recorderFailed.catch(() => {});

    const playbackEnded = new Promise((resolve, reject) => {
      video.addEventListener("ended", resolve, { once: true });
      video.addEventListener("error", () => reject(new Error("The video stopped before compression finished.")), { once: true });
    });
    recorder.start(1000);
    const playbackStarted = video.play();
    video.muted = false;
    await playbackStarted;
    const updateProgress = () => {
      reportProgress(Math.min(100, Math.floor(video.currentTime / video.duration * 100)));
      if (!video.ended) animationFrame = requestAnimationFrame(updateProgress);
    };
    updateProgress();
    await Promise.race([playbackEnded, recorderFailed]);
    if (recorder.state !== "inactive") recorder.stop();

    const blob = await recording;
    const fileName = file.name.replace(/\.[^.]+$/, "") + ".webm";
    return new File([blob], fileName, { type: blob.type || "video/webm" });
  } catch (error) {
    if (recorder && recorder.state !== "inactive") recorder.stop();
    if (recording) await recording.catch(() => {});
    throw error;
  } finally {
    if (animationFrame) cancelAnimationFrame(animationFrame);
    if (sourceStream) sourceStream.getTracks().forEach((track) => track.stop());
    if (audioContext) await audioContext.close();
    video.pause();
    video.removeAttribute("src");
    URL.revokeObjectURL(sourceUrl);
  }
}

function initializeLiveMonitoring() {
  const startButton = document.getElementById("startLive");
  const stopButton = document.getElementById("stopLive");
  if (!startButton || !stopButton) return;

  const video = document.getElementById("cameraVideo");
  const output = document.getElementById("annotatedFrame");
  const canvas = document.getElementById("frameCanvas");
  const stage = document.getElementById("cameraStage");
  const placeholder = document.getElementById("cameraPlaceholder");
  const errorBox = document.getElementById("liveError");
  const status = document.getElementById("liveStatus");
  const recordDot = document.getElementById("recordDot");
  const liveClock = document.getElementById("liveClock");
  let stream = null;
  let sessionId = null;
  let timer = null;
  let sending = false;
  let previousObjectUrl = null;
  let startedAt = 0;

  const showError = (message) => {
    errorBox.textContent = message;
    errorBox.hidden = false;
  };
  const cameraErrorMessage = (error) => {
    const messages = {
      NotAllowedError: "Camera permission is blocked. Allow camera access for 127.0.0.1 in your browser’s site settings, then try again.",
      NotFoundError: "No camera was found. Connect a webcam and try again.",
      NotReadableError: "The camera is busy or unavailable. Close other apps using it and retry.",
      OverconstrainedError: "The selected camera does not support the requested settings. Try another camera.",
    };
    return messages[error.name] || error.message || "Camera access failed. Check camera permissions and try again.";
  };
  const updateClock = () => {
    if (!startedAt) return;
    const seconds = Math.floor((Date.now() - startedAt) / 1000);
    liveClock.textContent = [Math.floor(seconds / 3600), Math.floor((seconds % 3600) / 60), seconds % 60]
      .map((value) => String(value).padStart(2, "0")).join(":");
  };
  const applyCounts = (counts, total, density) => {
    document.getElementById("liveTotal").textContent = total;
    document.getElementById("liveCars").textContent = counts.car || 0;
    document.getElementById("liveBikes").textContent = counts.bike || 0;
    document.getElementById("liveBuses").textContent = counts.bus || 0;
    document.getElementById("liveTrucks").textContent = counts.truck || 0;
    document.getElementById("liveDensity").textContent = density;
  };
  const sendFrame = async () => {
    if (sending || !sessionId || video.readyState < 2) return;
    sending = true;
    try {
      const width = Math.min(video.videoWidth, 960);
      const height = Math.round(video.videoHeight * width / video.videoWidth);
      canvas.width = width;
      canvas.height = height;
      canvas.getContext("2d").drawImage(video, 0, 0, width, height);
      const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.78));
      if (!blob) throw new Error("Could not capture a frame from the camera.");
      const response = await fetch(`/api/live/frame/${sessionId}`, {
        method: "POST",
        headers: { "Content-Type": "image/jpeg" },
        body: blob,
      });
      if (!response.ok) {
        const detail = await response.json();
        throw new Error(detail.error || "Live frame processing failed.");
      }
      const counts = JSON.parse(response.headers.get("X-Traffic-Counts") || "{}");
      applyCounts(counts, response.headers.get("X-Traffic-Total") || 0, response.headers.get("X-Traffic-Density") || "Awaiting data");
      status.innerHTML = "<i></i> Monitoring";
      document.getElementById("liveViewTitle").textContent = "Camera is monitoring";
      if (previousObjectUrl) URL.revokeObjectURL(previousObjectUrl);
      previousObjectUrl = URL.createObjectURL(await response.blob());
      output.src = previousObjectUrl;
      updateClock();
    } catch (error) {
      status.innerHTML = "<i></i> Frame error";
      showError(error.message);
      if (timer) window.clearInterval(timer);
      timer = null;
    } finally {
      sending = false;
    }
  };

  startButton.addEventListener("click", async () => {
    startButton.disabled = true;
    errorBox.hidden = true;
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error("This browser does not support camera access. Use a current browser over localhost or HTTPS.");
      }
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" } },
        audio: false,
      });
      video.srcObject = stream;
      await video.play();
      const response = await fetch("/api/live/start", { method: "POST" });
      if (!response.ok) throw new Error("Could not start the live detection session.");
      sessionId = (await response.json()).session_id;
      stage.classList.add("camera-active");
      placeholder.hidden = true;
      recordDot.classList.add("recording");
      status.innerHTML = "<i></i> Connecting";
      document.getElementById("liveViewTitle").textContent = "Connecting to camera…";
      startButton.hidden = true;
      stopButton.disabled = false;
      startedAt = Date.now();
      timer = window.setInterval(sendFrame, 700);
      sendFrame();
    } catch (error) {
      if (stream) stream.getTracks().forEach((track) => track.stop());
      stream = null;
      video.srcObject = null;
      startButton.disabled = false;
      showError(cameraErrorMessage(error));
    }
  });

  stopButton.addEventListener("click", async () => {
    stopButton.disabled = true;
    if (timer) window.clearInterval(timer);
    timer = null;
    if (stream) stream.getTracks().forEach((track) => track.stop());
    stream = null;
    video.srcObject = null;
    stage.classList.remove("camera-active");
    placeholder.hidden = false;
    recordDot.classList.remove("recording");
    status.innerHTML = "<i></i> Camera idle";
    document.getElementById("liveViewTitle").textContent = "Camera feed";
    startedAt = 0;
    try {
      if (sessionId) {
        const response = await fetch(`/api/live/stop/${sessionId}`, { method: "POST" });
        if (!response.ok) throw new Error("Could not save this live session.");
        const result = await response.json();
        applyCounts(result.counts, result.total, result.density);
      }
    } catch (error) {
      showError(error.message);
    } finally {
      sessionId = null;
      startButton.hidden = false;
      startButton.disabled = false;
      stopButton.disabled = true;
      if (previousObjectUrl) URL.revokeObjectURL(previousObjectUrl);
      previousObjectUrl = null;
      output.removeAttribute("src");
    }
  });
}

async function initializeAnalytics() {
  const timelineCanvas = document.getElementById("timelineChart");
  if (!timelineCanvas) return;
  const emptyAll = () => document.querySelectorAll(".chart-empty").forEach((element) => { element.hidden = false; });
  try {
    const response = await fetch("/api/analytics");
    if (!response.ok) throw new Error("Analytics data could not be loaded.");
    const data = await response.json();
    if (!window.Chart) {
      document.querySelectorAll(".chart-empty").forEach((element) => {
        element.hidden = false;
        element.textContent = "Charts need an internet connection to load Chart.js.";
      });
      return;
    }
    const palette = ["#9b7cff", "#55b8ff", "#ffb65c", "#62d6ab", "#ff7890"];
    const categoryNames = ["Cars", "Bikes", "Buses", "Trucks", "Auto-rickshaws"];
    const categoryKeys = ["car", "bike", "bus", "truck", "auto_rickshaw"];
    const categoryValues = categoryKeys.map((key) => data.categories[key] || 0);
    const hasCategoryData = categoryValues.some((value) => value > 0);
    timelineCanvas.closest(".chart-container").querySelector(".chart-empty").hidden = data.timeline.length > 0;
    timelineCanvas.hidden = data.timeline.length === 0;
    new Chart(timelineCanvas, {
      type: "line",
      data: {
        labels: data.timeline.map((item) => new Date(item.time).toLocaleString()),
        datasets: [{ label: "Unique vehicles observed", data: data.timeline.map((item) => item.total), borderColor: "#9b7cff", backgroundColor: "rgba(155,124,255,.13)", fill: true, tension: .35, pointRadius: 3, borderWidth: 2 }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { color: "#85859d", maxTicksLimit: 7 }, grid: { display: false } }, y: { beginAtZero: true, ticks: { color: "#85859d", precision: 0 }, grid: { color: "rgba(153,153,180,.12)" } } } },
    });
    const categoryCanvas = document.getElementById("categoryChart");
    categoryCanvas.closest(".chart-container").querySelector(".chart-empty").hidden = hasCategoryData;
    categoryCanvas.hidden = !hasCategoryData;
    if (hasCategoryData) {
      new Chart(categoryCanvas, { type: "doughnut", data: { labels: categoryNames, datasets: [{ data: categoryValues, backgroundColor: palette, borderColor: "#17182e", borderWidth: 4, hoverOffset: 5 }] }, options: { responsive: true, maintainAspectRatio: false, cutout: "72%", plugins: { legend: { display: false } } } });
    }
    document.getElementById("categoryLegend").innerHTML = categoryNames.map((name, index) =>
      `<span><i style="background:${palette[index]}"></i>${name}<strong>${categoryValues[index]}</strong></span>`).join("");
    const densityValues = ["Low Traffic", "Medium Traffic", "High Traffic"].map((key) => data.densities[key] || 0);
    const densityCanvas = document.getElementById("densityChart");
    const hasDensity = densityValues.some((value) => value > 0);
    densityCanvas.closest(".chart-container").querySelector(".chart-empty").hidden = hasDensity;
    densityCanvas.hidden = !hasDensity;
    if (hasDensity) {
      new Chart(densityCanvas, { type: "bar", data: { labels: ["Low", "Medium", "High"], datasets: [{ data: densityValues, backgroundColor: ["#62d6ab", "#ffb65c", "#ff7890"], borderRadius: 6, maxBarThickness: 45 }] }, options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { ticks: { color: "#a1a1b5" }, grid: { display: false } }, y: { beginAtZero: true, ticks: { color: "#85859d", precision: 0 }, grid: { color: "rgba(153,153,180,.12)" } } } } });
    }
  } catch (error) {
    emptyAll();
    document.querySelectorAll(".chart-empty").forEach((element) => { element.textContent = error.message; });
  }
}
