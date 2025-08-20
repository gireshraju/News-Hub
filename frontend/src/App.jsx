import { useState, useEffect, useCallback } from "react";
import "./App.css";

const API_BASE_URL = "http://localhost:8000";

const REGIONS = {
  Asia: ["india"],
  "North America": ["usa","canada"],
  Europe: ["uk", "germany"],
  Oceania: ["australia"],
};

const SPORTS_CATEGORIES = [
  { id: "cricket", name: "Cricket", icon: "🏏" },
  { id: "football", name: "Football", icon: "⚽" },
  { id: "tennis", name: "Tennis", icon: "🎾" },
  { id: "basketball", name: "Basketball", icon: "🏀" },
  { id: "hockey", name: "Hockey", icon: "🏒" },
];

function hostFromUrl(url) {
  try {
    const u = new URL(url);
    return u.hostname.replace("www.", "");
  } catch {
    return "";
  }
}

function normalizeNewsItem(item, extra = {}) {
  return {
    title: item.title || "No title",
    link: item.link || "#",
    published: item.published || item.updated || null,
    summary: item.summary || "",
    image: item.image || null,
    source: item.source || hostFromUrl(item.link) || extra.source || "",
    ...extra,
  };
}

// Truncate text to a certain length
function truncateText(text, length = 100) {
    if (text.length <= length) {
        return text;
    }
    return text.substring(0, length) + "...";
}


function App() {
  const [mode, setMode] = useState("global");
  const [selectedRegion, setSelectedRegion] = useState(null);
  const [selectedCountry, setSelectedCountry] = useState(null);
  const [sport, setSport] = useState("cricket");
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    setError(null);
    setItems([]);
  }, [mode]);

  const fetchGlobal = useCallback(async () => {
    setLoading(true);
    setError(null);
    setItems([]);
    try {
      const resp = await fetch(`${API_BASE_URL}/api/news/usa`);
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.detail || `HTTP ${resp.status}`);
      }
      const data = await resp.json();
      const global = (data.global_news || []).map((it) =>
        normalizeNewsItem(it, { source: hostFromUrl(it.link) })
      );
      setItems(global);
    } catch (e) {
      setError(`Failed to fetch global news: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchLocal = useCallback(async (country) => {
    if (!country) return;
    setLoading(true);
    setError(null);
    setItems([]);
    try {
      const resp = await fetch(`${API_BASE_URL}/api/news/${country}`);
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.detail || `HTTP ${resp.status}`);
      }
      const data = await resp.json();
      const local = (data.local_news || []).map((it) =>
        normalizeNewsItem(it, { source: hostFromUrl(it.link) || country })
      );
      setItems(local);
    } catch (e) {
      setError(`Failed to fetch local news for ${country}: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchSports = useCallback(async (category) => {
    setLoading(true);
    setError(null);
    setItems([]);
    try {
      const resp = await fetch(`${API_BASE_URL}/api/sports/${category}`);
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        throw new Error(err.detail || `HTTP ${resp.status}`);
      }
      const data = await resp.json();
      const sitems = (data || []).map((it) =>
        normalizeNewsItem(it, {
          source: hostFromUrl(it.link),
          sport: category,
        })
      );
      setItems(sitems);
    } catch (e) {
      setError(`Failed to fetch sports (${category}): ${e.message}`);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (mode === "global") {
      fetchGlobal();
    } else if (mode === "sports") {
      fetchSports(sport);
    } else {
      if (selectedCountry) {
        fetchLocal(selectedCountry);
      } else {
        setItems([]);
      }
    }
  }, [mode, selectedCountry, sport, fetchGlobal, fetchLocal, fetchSports]);

  return (
    <div className="App">
      <header className="app-header">
        <div className="header-content">
          <div className="logo-section">
            <h1>NewsHub</h1>
            <p>Your personalized news aggregator</p>
          </div>
          <nav className="navigation">
            <div className="mode-toggle">
              <button
                className={mode === "global" ? "nav-btn active" : "nav-btn"}
                onClick={() => setMode("global")}
                disabled={loading}
              >
                <span className="nav-icon">🌍</span>
                <span className="nav-text">Global</span>
              </button>
              <button
                className={mode === "local" ? "nav-btn active" : "nav-btn"}
                onClick={() => setMode("local")}
                disabled={loading}
              >
                <span className="nav-icon">📍</span>
                <span className="nav-text">Local</span>
              </button>
              <button
                className={mode === "sports" ? "nav-btn active" : "nav-btn"}
                onClick={() => setMode("sports")}
                disabled={loading}
              >
                <span className="nav-icon">⚽</span>
                <span className="nav-text">Sports</span>
              </button>
            </div>
          </nav>
        </div>

        {mode === "sports" && (
          <div className="category-nav-container">
            <div className="category-nav">
              {SPORTS_CATEGORIES.map((cat) => (
                <button
                  key={cat.id}
                  onClick={() => setSport(cat.id)}
                  className={
                    sport === cat.id ? "category-btn active" : "category-btn"
                  }
                  disabled={loading}
                >
                  <span className="category-icon">{cat.icon}</span>
                  <span className="category-name">{cat.name}</span>
                </button>
              ))}
            </div>
          </div>
        )}

        {mode === "local" && (
          <div className="location-selector">
            {!selectedRegion && !selectedCountry && (
              <div className="selector-panel">
                <h3>Select a region</h3>
                <div className="region-grid">
                  {Object.keys(REGIONS).map((r) => (
                    <button
                      key={r}
                      onClick={() => setSelectedRegion(r)}
                      disabled={loading}
                      className="region-btn"
                    >
                      {r}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {selectedRegion && !selectedCountry && (
              <div className="selector-panel">
                <div className="selector-header">
                  <button
                    onClick={() => setSelectedRegion(null)}
                    disabled={loading}
                    className="back-btn"
                  >
                    &larr;
                  </button>
                  <h3>Select a country in {selectedRegion}</h3>
                </div>
                <div className="country-grid">
                  {REGIONS[selectedRegion].map((c) => (
                    <button
                      key={c}
                      onClick={() => setSelectedCountry(c)}
                      disabled={loading}
                      className="country-btn"
                    >
                      {c.toUpperCase()}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {selectedCountry && (
              <div className="selected-location">
                <div className="location-info">
                  <span>Viewing news for: </span>
                  <span className="location-name">
                    {selectedCountry.toUpperCase()}
                  </span>
                </div>
                <div className="location-actions">
                  <button
                    onClick={() => setSelectedCountry(null)}
                    disabled={loading}
                    className="action-btn secondary"
                  >
                    Change Location
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </header>

      <main className="main-content">
        {loading && (
          <div className="loading-container">
            <div className="spinner"></div>
            <p>Loading news...</p>
          </div>
        )}

        {error && (
          <div className="error-container">
            <div className="error-icon">⚠️</div>
            <p className="error-message">{error}</p>
            <button
              onClick={() => window.location.reload()}
              className="action-btn"
            >
              Try Again
            </button>
          </div>
        )}

        {!loading && !error && (
          <div className="news-grid">
            {items.length === 0 ? (
              <div className="empty-state">
                <div className="empty-icon">📰</div>
                <h3>No news to display</h3>
                <p>Try selecting a different category or region</p>
              </div>
            ) : (
              items.map((item, index) => (
                <article className="news-card" key={index}>
                  <a
                    href={item.link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="card-link"
                  >
                    {item.image && (
                      <div className="card-image">
                        <img src={item.image} alt={item.title} />
                      </div>
                    )}
                    <div className="card-content">
                      <div className="card-meta">
                        <span className="source">{item.source}</span>
                        {item.published && (
                          <span className="date">
                            {new Date(item.published).toLocaleDateString()}
                          </span>
                        )}
                      </div>
                      <h3 className="card-title">{truncateText(item.title, 80)}</h3>
                      <div className="card-footer">
                        <span className="read-more">Read full story &rarr;</span>
                      </div>
                    </div>
                  </a>
                </article>
              ))
            )}
          </div>
        )}
      </main>

      <footer className="app-footer">
        <div className="footer-content">
          <p>NewsHub • Your personalized news aggregator</p>
          <p>Powered by FastAPI & React</p>
        </div>
      </footer>
    </div>
  );
}

export default App;
