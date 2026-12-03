import { ChangeEvent, FormEvent, useEffect, useState } from "react";
import "./App.css";

type Video = {
  id: number;
  name: string;
  description: string;
  video_file: string;
  created_at: string;
  updated_at: string;
};

const API_BASE_URL = "http://127.0.0.1:8000/api/v1";
const BACKEND_URL = "http://127.0.0.1:8000";

function App() {
  const [videos, setVideos] = useState<Video[]>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [videoFile, setVideoFile] = useState<File | null>(null);

  const [isUploading, setIsUploading] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadVideos = async () => {
    try {
      setIsLoading(true);
      setError("");

      const response = await fetch(`${API_BASE_URL}/videos/`);

      if (!response.ok) {
        throw new Error("Failed to load videos.");
      }

      const data = await response.json();

      setVideos(Array.isArray(data) ? data : []);
    } catch {
      setError(
        "Could not load videos. Make sure the Django server is running."
      );
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadVideos();
  }, []);

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0] ?? null;

    setVideoFile(file);
    setError("");
    setSuccess("");
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    setError("");
    setSuccess("");

    if (!name.trim()) {
      setError("Please enter a video name.");
      return;
    }

    if (!videoFile) {
      setError("Please choose a video file.");
      return;
    }

    const formData = new FormData();

    formData.append("name", name.trim());
    formData.append("description", description);
    formData.append("video_file", videoFile);

    try {
      setIsUploading(true);

      const response = await fetch(`${API_BASE_URL}/videos/`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        const message =
          data.video_file?.[0] ||
          data.name?.[0] ||
          "Video upload failed.";

        throw new Error(message);
      }

      setVideos((currentVideos) => [data, ...currentVideos]);

      setName("");
      setDescription("");
      setVideoFile(null);

      const fileInput = document.getElementById(
        "video-file"
      ) as HTMLInputElement | null;

      if (fileInput) {
        fileInput.value = "";
      }

      setSuccess("Video uploaded successfully.");
    } catch (uploadError) {
      if (uploadError instanceof Error) {
        setError(uploadError.message);
      } else {
        setError("Video upload failed.");
      }
    } finally {
      setIsUploading(false);
    }
  };

  const getVideoUrl = (video: Video) => {
    if (video.video_file.startsWith("http")) {
      return video.video_file;
    }

    return `${BACKEND_URL}${video.video_file}`;
  };

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <p className="eyebrow">PERSONAL VIDEO PLATFORM</p>

          <h1>My Video Library</h1>

          <p className="subtitle">
            Upload your videos and watch them directly from your library.
          </p>
        </div>
      </header>

      <main className="container">
        <section className="upload-card">
          <div className="section-heading">
            <div>
              <h2>Upload New Video</h2>
              <p>Add a video to your personal library.</p>
            </div>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label htmlFor="video-name">Video Name</label>

              <input
                id="video-name"
                type="text"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="Enter video name"
                maxLength={200}
                disabled={isUploading}
              />
            </div>

            <div className="form-group">
              <label htmlFor="video-description">Description</label>

              <textarea
                id="video-description"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                placeholder="Write a short description..."
                rows={5}
                disabled={isUploading}
              />
            </div>

            <div className="form-group">
              <label htmlFor="video-file">Video File</label>

              <label
                htmlFor="video-file"
                className={`file-dropzone ${
                  videoFile ? "file-selected" : ""
                }`}
              >
                <span className="upload-icon">↑</span>

                {videoFile ? (
                  <>
                    <strong>{videoFile.name}</strong>
                    <span>{formatFileSize(videoFile.size)}</span>
                  </>
                ) : (
                  <>
                    <strong>Choose a video from your computer</strong>
                    <span>MP4, WebM or MOV — maximum 500 MB</span>
                  </>
                )}
              </label>

              <input
                id="video-file"
                type="file"
                accept=".mp4,.webm,.mov,video/mp4,video/webm,video/quicktime"
                onChange={handleFileChange}
                disabled={isUploading}
                hidden
              />
            </div>

            {error && <div className="message error">{error}</div>}

            {success && (
              <div className="message success">{success}</div>
            )}

            <button
              className="upload-button"
              type="submit"
              disabled={isUploading}
            >
              {isUploading ? "Uploading..." : "Upload Video"}
            </button>
          </form>
        </section>

        <section className="library-section">
          <div className="section-heading">
            <div>
              <h2>Your Videos</h2>

              <p>
                {videos.length} video{videos.length === 1 ? "" : "s"} in
                your library.
              </p>
            </div>
          </div>

          {isLoading ? (
            <div className="empty-state">
              <p>Loading your videos...</p>
            </div>
          ) : videos.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">▶</div>

              <h3>No videos yet</h3>

              <p>
                Upload your first video and it will appear here.
              </p>
            </div>
          ) : (
            <div className="video-grid">
              {videos.map((video) => (
                <article className="video-card" key={video.id}>
                  <div className="video-player">
                    <video
                      controls
                      preload="metadata"
                      src={getVideoUrl(video)}
                    >
                      Your browser does not support video playback.
                    </video>
                  </div>

                  <div className="video-info">
                    <h3>{video.name}</h3>

                    {video.description && (
                      <p>{video.description}</p>
                    )}

                    <time>
                      {formatDate(video.created_at)}
                    </time>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

function formatFileSize(bytes: number) {
  const megabytes = bytes / (1024 * 1024);

  return `${megabytes.toFixed(2)} MB`;
}

function formatDate(value: string) {
  return new Date(value).toLocaleString();
}

export default App;