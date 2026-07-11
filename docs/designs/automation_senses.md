# Subsystem Design Document — Automation & Senses Subsystem

---

## 1. Feature Overview

The **Automation & Senses Subsystem** enables NOVA to interact with external websites, extract data, and read the active Windows screen. It has two main modules: the **Browser Automation Plugin** (utilizing Playwright to launch browser contexts, navigate sites, and trigger element clicks) and the **Vision Subsystem** (utilizing MSS to capture desktop frames and standard OCR adapters to localize coordinates of target texts on the screen).

---

## 2. Functional Requirements

- **FR-1**: Launch and control local browser instances (Chromium/Firefox) in headful or headless modes via Playwright.
- **FR-2**: Navigate to specific URLs, extract raw page text, and input values into HTML forms.
- **FR-3**: Simulate mouse clicks on DOM elements matching CSS selector rules.
- **FR-4**: Capture high-fps screenshots of primary or auxiliary Windows displays using MSS.
- **FR-5**: Perform Optical Character Recognition (OCR) on screen captures to extract text.
- **FR-6**: Coordinate screen OCR text regions to return precise $(X, Y)$ coordinates for mouse automation triggers.

---

## 3. Non-Functional Requirements

- **NFR-1 (Browser Sandbox)**: Browser contexts must isolate user sessions, clearing cookies and local storage on shutdown to protect credential states.
- **NFR-2 (Capture Latency)**: Capturing the screen using MSS must complete in under $35\text{ms}$.
- **NFR-3 (Resolution Mappings)**: Element coordinates must scale correctly on high-DPI Windows layouts to prevent misaligned clicking.
- **NFR-4 (Local Execution)**: Screen frame buffers and OCR operations must execute locally.

---

## 4. User Flow

```
      [User Goal: "Open YouTube and search Python"]
                          │
                          ▼
            [Action Router dispatches step]
                          │
         ┌────────────────┴────────────────┐
         ▼ (Browser Action)                ▼ (Vision Action)
[Launch Playwright Chromium]       [Capture Screen via MSS]
         │                                 │
         ▼ (Navigate URL)                  ▼
[Navigate to youtube.com]          [Process OCR via cv2]
         │                                 │
         ▼ (Input Search)                  ▼
[Type 'Python' & Click Search]     [Extract text coordinates (X,Y)]
```

---

## 5. Architecture

Decoupled into dynamic plugins (Browser) and concrete infrastructure adapters (Vision/OCR).

```
+-------------------------------------------------------------+
|                     Domain Layer (Interfaces)               |
|  - IPlugin (Implemented by BrowserPlugin)                   |
+------------------------------▲------------------------------+
                               │
+------------------------------┴------------------------------+
|                     Core Application Layer                  |
|  - ActionRouter (Dispatches steps to Browser & Vision)      |
+------------------------------┬------------------------------+
                               │
+------------------------------▼------------------------------+
|                     Infrastructure Layer                    |
|  - Playwright Browser Driver                                |
|  - MSS Frame Ingestion Engine                               |
|  - OCR Engine Adapter (Tesseract/PaddleOCR wrapper)         |
+-------------------------------------------------------------+
```

---

## 6. Folder Structure

```
src/nova/plugins/browser/
├── __init__.py
├── manifest.json       # Metadata declaring 'FILESYSTEM_WRITE', 'NETWORK_ACCESS'
└── browser_plugin.py   # Playwright automation class
src/nova/infrastructure/vision/
├── __init__.py
└── screen_capture.py   # MSS capture, OpenCV formatting, and OCR coordinate engines
```

---

## 7. Classes

### `BrowserPlugin`
Subclasses `BasePlugin`. Manages Playwright browser instances, tabs, page navigations, and click dispatchers.

### `ScreenCaptureManager`
Coordinates MSS captures, compiles OpenCV matrix arrays, and manages coordinate offsets.

### `OCREngine`
Interface wrapper surrounding local OCR libraries. Locates bounding box areas matching target text strings.

---

## 8. Interfaces

Managed through the standard dynamic `IPlugin` contracts.

---

## 9. Dependencies

- **playwright** (>=1.42.0): Automated web driver.
- **mss** (>=9.0.1): High-performance screen capture.
- **opencv-python** (>=4.9.0): Image manipulation.

---

## 10. Risks & Mitigations

### Risk A: High-DPI Coordinate Misalignment
- *Description*: High-DPI Windows settings apply scaling factors (e.g. 150%) to pixels. If OCR detects coordinates at scale $1.0$ but the OS mouse controller clicks at scale $1.5$, clicks will land offset from targets.
- *Mitigation*: Query Windows User32 system scale APIs via `pywin32` dynamically and divide the raw coordinates by the scaling factor before dispatching mouse clicks.

---

## 11. Security Considerations

- Web automation handles could visit malicious sites. Playwright must disable Javascript execution permissions in context settings unless required by the target site.
- Restrict browser file upload triggers to designated workspace folders only.

---

## 12. Performance Considerations

- **Playwright Threading**: Playwright is async-centric. Running it within synchronous thread contexts requires spawning a loop using `async_to_sync` wrappers or running Playwright's synchronous API `sync_playwright`. We will use `sync_playwright` to align with the core synchronous plugin execution models.

---

## 13. Logging Strategy

- Log browser instance creations, active URLs visited, element locate failures, capture frame sizes, and OCR confidence metrics.
- Never capture or write text characters parsed from passwords input forms into log files.

---

## 14. Error Handling Strategy

- Catch browser connection timeouts, missing element selectors, and screen capture access blocks. 
- Return clear error dictionary outputs: `{"success": False, "message": "Element matching selector '#search' not found."}` to allow the Plan Repair loop to self-heal.

---

## 15. Testing Strategy

- **Unit Tests**:
  - Mock Playwright page operations and browser contexts to run isolated tests.
  - Mock OpenCV matrix arrays to verify OCR text coordinate logic.

---

## 16. Future Improvements

- Incorporate local visual grounding models (e.g. Florence-2) to locate buttons and boxes semantically without relying on DOM selectors or standard OCR.

---

## 17. Estimated Complexity

- **Rating**: **High**
- **Justification**: Playwright execution locks and high-DPI mouse scaling calculations require precise operating system API integrations.

---

## 18. API Design

```python
class BrowserPlugin(BasePlugin):
    def initialize(self) -> bool: ...
    def execute(self, action: str, arguments: Dict[str, Any]) -> Dict[str, Any]: ...
    def shutdown(self) -> None: ...

class ScreenCaptureManager:
    def capture_screen(self) -> str: ...
    def find_text_coordinates(self, target_text: str) -> Optional[Tuple[int, int]]: ...
```

---

## 19. Configuration Requirements

YAML settings inside `defaults.yaml`:
```yaml
automation:
  headless: false
  timeout_ms: 10000
  screenshot_directory: "data/screenshots/"
```

---

## 20. Acceptance Criteria

- **AC-1**: Executing `navigate_url` launches the browser and loads the web page content.
- **AC-2**: Querying `extract_text` returns the text body of the loaded webpage.
- **AC-3**: Invoking screen captures creates a valid PNG screenshot file in the configured directory under $35\text{ms}$.
- **AC-4**: Finding a string returns correct coordinate positions matching its visual screen location.
