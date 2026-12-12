import { Route, Routes } from "react-router-dom";

import Layout from "./components/Layout";
import { PlaceholderPage } from "./components/PlaceholderPage";
import Benchmarks from "./pages/Benchmarks";
import Calibration from "./pages/Calibration";
import Compilation from "./pages/Compilation";
import Datasets from "./pages/Datasets";
import Experiments from "./pages/Experiments";
import Hardware from "./pages/Hardware";
import Models from "./pages/Models";
import Overview from "./pages/Overview";
import Quantization from "./pages/Quantization";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Overview />} />
        <Route path="models" element={<Models />} />
        <Route path="datasets" element={<Datasets />} />
        <Route
          path="training"
          element={
            <PlaceholderPage
              title="Training"
              description="Run reproducible YOLOv8n training jobs on FaultSeg and inspect per-class metrics."
              items={[
                "FaultSeg download and checksum verification",
                "Label conversion and split validation",
                "Fixed-seed YOLOv8n training",
                "mAP, confusion matrix, and checkpoint output",
              ]}
            />
          }
        />
        <Route path="calibration" element={<Calibration />} />
        <Route path="quantization" element={<Quantization />} />
        <Route path="compilation" element={<Compilation />} />
        <Route
          path="deployment"
          element={
            <PlaceholderPage
              title="Deployment"
              description="Stage compiled MPKs and record DevKit readiness, runtime versions, and deployment provenance."
              items={[
                "Read-only DevKit audit",
                "MPK transfer and checksum verification",
                "Neat/pyneat runtime readiness",
                "Deployment manifest",
              ]}
            />
          }
        />
        <Route path="benchmarks" element={<Benchmarks />} />
        <Route path="experiments" element={<Experiments />} />
        <Route
          path="reports"
          element={
            <PlaceholderPage
              title="Reports"
              description="Export experiment evidence as JSON, CSV, Markdown, and HTML with limitations attached."
              items={[
                "JSON result bundle",
                "CSV metric export",
                "Markdown and HTML reports",
                "Explicit unavailable/unsupported sections",
              ]}
            />
          }
        />
        <Route path="hardware" element={<Hardware />} />
        <Route
          path="settings"
          element={
            <PlaceholderPage
              title="Settings"
              description="Inspect runtime paths, default safety switches, and version information."
              items={[
                "Data and artifact roots",
                "Remote execution safety switch",
                "Database location",
                "SDK and runtime version inventory",
              ]}
            />
          }
        />
      </Route>
    </Routes>
  );
}
