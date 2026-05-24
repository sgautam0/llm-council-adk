import { useEffect, useState } from 'react';
import { api } from '../api';
import './Settings.css';

function emptyMcp() {
  return {
    id: crypto.randomUUID(),
    name: 'New MCP server',
    enabled: true,
    transport: 'stdio',
    command: '',
    args: [],
    url: '',
    env: {},
  };
}

export default function Settings({ isOpen, onClose }) {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const [modelPresets, setModelPresets] = useState([]);
  const [mcpPresets, setMcpPresets] = useState([]);
  const [settingsProfiles, setSettingsProfiles] = useState([]);
  const [keyStatus, setKeyStatus] = useState({});
  const [councilModels, setCouncilModels] = useState([]);
  const [chairmanModel, setChairmanModel] = useState('');
  const [titleModel, setTitleModel] = useState('');
  const [enableGoogleSearch, setEnableGoogleSearch] = useState(false);
  const [mcpServers, setMcpServers] = useState([]);
  const [newModelId, setNewModelId] = useState('');

  useEffect(() => {
    if (!isOpen) return;
    loadSettings();
  }, [isOpen]);

  const loadSettings = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getSettings();
      setCouncilModels(data.council_models || []);
      setChairmanModel(data.chairman_model || '');
      setTitleModel(data.title_model || '');
      setEnableGoogleSearch(!!data.enable_google_search);
      setMcpServers(data.mcp_servers || []);
      setModelPresets(data.model_presets || []);
      setMcpPresets(data.mcp_presets || []);
      setSettingsProfiles(data.settings_profiles || []);
      setKeyStatus({
        openrouter: data.has_openrouter_key,
        gemini: data.has_gemini_key,
      });
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      await api.updateSettings({
        council_models: councilModels,
        chairman_model: chairmanModel,
        title_model: titleModel,
        enable_google_search: enableGoogleSearch,
        mcp_servers: mcpServers,
      });
      onClose(true);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const applyProfile = (profile) => {
    setCouncilModels(profile.council_models || []);
    setChairmanModel(profile.chairman_model || '');
    setTitleModel(profile.title_model || '');
    setEnableGoogleSearch(!!profile.enable_google_search);
    setMcpServers([]);
    setError(null);
  };

  const handleReset = async () => {
    if (
      !window.confirm(
        'Reset all council settings to defaults? MCP servers will be cleared.'
      )
    ) {
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const data = await api.resetSettings();
      setCouncilModels(data.council_models || []);
      setChairmanModel(data.chairman_model || '');
      setTitleModel(data.title_model || '');
      setEnableGoogleSearch(!!data.enable_google_search);
      setMcpServers(data.mcp_servers || []);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const statusSummary = [
    keyStatus.gemini ? 'Gemini ✓' : 'Gemini ✗',
    keyStatus.openrouter ? 'OpenRouter ✓' : 'OpenRouter ✗',
    `${councilModels.length} council member${councilModels.length === 1 ? '' : 's'}`,
    enableGoogleSearch ? 'Search on' : 'Search off',
  ].join(' · ');

  const addModel = (id) => {
    const trimmed = (id || newModelId).trim();
    if (!trimmed || councilModels.includes(trimmed)) return;
    setCouncilModels([...councilModels, trimmed]);
    setNewModelId('');
  };

  const removeModel = (id) => {
    setCouncilModels(councilModels.filter((m) => m !== id));
  };

  const addMcpFromPreset = (preset) => {
    setMcpServers([
      ...mcpServers,
      {
        id: crypto.randomUUID(),
        name: preset.name,
        enabled: true,
        transport: preset.transport,
        command: preset.command || '',
        args: preset.args || [],
        url: preset.url || '',
        env: {},
      },
    ]);
  };

  const updateMcp = (index, field, value) => {
    const next = [...mcpServers];
    next[index] = { ...next[index], [field]: value };
    setMcpServers(next);
  };

  const removeMcp = (index) => {
    setMcpServers(mcpServers.filter((_, i) => i !== index));
  };

  if (!isOpen) return null;

  return (
    <div className="settings-overlay" onClick={() => onClose(false)}>
      <div
        className="settings-panel"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-labelledby="settings-title"
      >
        <header className="settings-header">
          <h2 id="settings-title">Council Settings</h2>
          <button
            type="button"
            className="settings-close"
            onClick={() => onClose(false)}
            aria-label="Close"
          >
            ×
          </button>
        </header>

        {loading ? (
          <p className="settings-loading">Loading settings…</p>
        ) : (
          <div className="settings-body">
            <div className="settings-status-banner">{statusSummary}</div>

            <section className="settings-section">
              <h3>Quick profiles</h3>
              <p className="settings-hint">
                Apply a preset, then Save. Use <strong>Gemini free tier</strong>{' '}
                if you only have <code>GEMINI_API_KEY</code>.
              </p>
              <div className="presets profile-presets">
                {settingsProfiles.map((profile) => (
                  <button
                    key={profile.id}
                    type="button"
                    className="preset-chip profile-chip"
                    onClick={() => applyProfile(profile)}
                    title={profile.description}
                  >
                    {profile.label}
                  </button>
                ))}
              </div>
            </section>

            <section className="settings-section">
              <h3>API keys</h3>
              <p className="settings-hint">
                Keys are set via environment variables (not stored here).
              </p>
              <ul className="key-status">
                <li className={keyStatus.openrouter ? 'ok' : 'missing'}>
                  OpenRouter: {keyStatus.openrouter ? 'configured' : 'missing'}
                </li>
                <li className={keyStatus.gemini ? 'ok' : 'missing'}>
                  Gemini: {keyStatus.gemini ? 'configured' : 'missing'}
                </li>
              </ul>
            </section>

            <section className="settings-section">
              <h3>Council members</h3>
              <p className="settings-hint">
                Models for Stages 1–2. Use <strong>gemini-2.5-flash</strong> with
                only <strong>one</strong> member on Gemini free tier (each message
                uses many API calls). OpenRouter IDs need credits.
              </p>
              <ul className="model-list">
                {councilModels.map((m) => (
                  <li key={m}>
                    <code>{m}</code>
                    <button
                      type="button"
                      className="btn-icon"
                      onClick={() => removeModel(m)}
                      title="Remove"
                    >
                      −
                    </button>
                  </li>
                ))}
              </ul>
              <div className="add-model-row">
                <input
                  type="text"
                  placeholder="model-id e.g. openai/gpt-4o"
                  value={newModelId}
                  onChange={(e) => setNewModelId(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && addModel()}
                />
                <button type="button" onClick={() => addModel()}>
                  Add
                </button>
              </div>
              {modelPresets.length > 0 && (
                <div className="presets">
                  <span className="presets-label">Presets:</span>
                  {modelPresets.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      className="preset-chip"
                      onClick={() => addModel(p.id)}
                      disabled={councilModels.includes(p.id)}
                    >
                      {p.label}
                    </button>
                  ))}
                </div>
              )}
            </section>

            <section className="settings-section">
              <h3>Chairman & title</h3>
              <label>
                Chairman (Stage 3 synthesis)
                <input
                  type="text"
                  value={chairmanModel}
                  onChange={(e) => setChairmanModel(e.target.value)}
                />
              </label>
              <label>
                Title generator
                <input
                  type="text"
                  value={titleModel}
                  onChange={(e) => setTitleModel(e.target.value)}
                />
              </label>
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={enableGoogleSearch}
                  onChange={(e) => setEnableGoogleSearch(e.target.checked)}
                />
                Enable Google Search on chairman (Gemini only)
              </label>
            </section>

            <section className="settings-section">
              <h3>MCP servers</h3>
              <p className="settings-hint">
                Tools attached to the chairman. HTTP/SSE works best in Docker;
                stdio requires npx in the API container.
              </p>
              {mcpPresets.length > 0 && (
                <div className="presets mcp-presets">
                  {mcpPresets.map((p) => (
                    <button
                      key={p.name}
                      type="button"
                      className="preset-chip"
                      onClick={() => addMcpFromPreset(p)}
                    >
                      + {p.name}
                    </button>
                  ))}
                </div>
              )}
              {mcpServers.map((srv, i) => (
                <div key={srv.id || i} className="mcp-card">
                  <div className="mcp-card-header">
                    <label className="checkbox-label">
                      <input
                        type="checkbox"
                        checked={srv.enabled}
                        onChange={(e) =>
                          updateMcp(i, 'enabled', e.target.checked)
                        }
                      />
                      <input
                        type="text"
                        className="mcp-name"
                        value={srv.name}
                        onChange={(e) => updateMcp(i, 'name', e.target.value)}
                      />
                    </label>
                    <button
                      type="button"
                      className="btn-icon"
                      onClick={() => removeMcp(i)}
                    >
                      Remove
                    </button>
                  </div>
                  <label>
                    Transport
                    <select
                      value={srv.transport}
                      onChange={(e) => updateMcp(i, 'transport', e.target.value)}
                    >
                      <option value="stdio">stdio</option>
                      <option value="sse">sse</option>
                      <option value="http">http</option>
                    </select>
                  </label>
                  {srv.transport === 'stdio' ? (
                    <>
                      <label>
                        Command
                        <input
                          type="text"
                          value={srv.command}
                          onChange={(e) =>
                            updateMcp(i, 'command', e.target.value)
                          }
                          placeholder="npx"
                        />
                      </label>
                      <label>
                        Args (space-separated)
                        <input
                          type="text"
                          value={(srv.args || []).join(' ')}
                          onChange={(e) =>
                            updateMcp(
                              i,
                              'args',
                              e.target.value.split(' ').filter(Boolean)
                            )
                          }
                          placeholder="-y @modelcontextprotocol/server-filesystem /tmp"
                        />
                      </label>
                    </>
                  ) : (
                    <label>
                      URL
                      <input
                        type="url"
                        value={srv.url}
                        onChange={(e) => updateMcp(i, 'url', e.target.value)}
                      />
                    </label>
                  )}
                </div>
              ))}
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setMcpServers([...mcpServers, emptyMcp()])}
              >
                + Add MCP server
              </button>
            </section>

            {error && <p className="settings-error">{error}</p>}
          </div>
        )}

        <footer className="settings-footer">
          <button
            type="button"
            className="btn-danger"
            onClick={handleReset}
            disabled={loading || saving}
          >
            Reset defaults
          </button>
          <div className="settings-footer-actions">
            <button type="button" onClick={() => onClose(false)}>
              Cancel
            </button>
            <button
              type="button"
              className="btn-primary"
              onClick={handleSave}
              disabled={loading || saving}
            >
              {saving ? 'Saving…' : 'Save settings'}
            </button>
          </div>
        </footer>
      </div>
    </div>
  );
}
