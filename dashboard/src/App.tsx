import { Route, Routes } from "react-router-dom";

import Layout from "./components/Layout";
import { PlaceholderPage } from "./components/PlaceholderPage";
import Datasets from "./pages/Datasets";
import Hardware from "./pages/Hardware";
import Overview from "./pages/Overview";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Overview />} />
        <Route
          path="models"
          element={
            <PlaceholderPage
              title="Models"
              description="Register PyTorch checkpoints, ONNX files, and compiled artifacts with hashes and metadata."
              items={[
                "YOLOv8n checkpoint registry",
                "ONNX opset 17 export",
                "PyTorch/ONNX parity checks",
                "Model hash and size tracking",
              ]}
            />
          }
        />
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
        <Route
          path="calibration"
          element={
            <PlaceholderPage
              title="Calibration"
              description="Build calibration sets A/B/C and export NHWC-ready artifacts for SiMa quantization."
              items={[
                "Stratified random calibration set",
                "Defect-heavy calibration set",
                "Lighting/domain-shift calibration set",
                "NHWC layout and MSE/minmax/entropy methods",
              ]}
            />
          }
        />
        <Route
          path="quantization"
          element={
            <PlaceholderPage
              title="Quantization"
              description="Prepare INT8, BF16, and mixed-precision experiment configurations without fabricating SiMa results."
              items={[
                "INT8 primary target",
                "BF16 preview configuration",
                "Mixed precision guarded by compiler support",
                "Accuracy and artifact-size comparison",
              ]}
            />
          }
        />
        <Route
          path="compilation"
          element={
            <PlaceholderPage
              title="Compilation"
              description="Track SiMa compile jobs, compiler logs, graph-cut variants, and MPK artifacts."
              items={[
                "Palette/ModelSDK version tracking",
                "YOLO graph inspection and optional head cut",
                "MPK artifact hash and logs",
                "Compile status without fake success claims",
              ]}
            />
          }
        />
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
        <Route
          path="benchmarks"
          element={
            <PlaceholderPage
              title="Benchmarks"
              description="Compare model-only and full-pipeline latency, throughput, memory, and telemetry-backed power."
              items={[
                "p50, p95, p99 latency",
                "FPS and throughput",
                "Model-only vs full pipeline",
                "Power/energy only with valid telemetry",
              ]}
            />
          }
        />
        <Route
          path="experiments"
          element={
            <PlaceholderPage
              title="Experiments"
              description="Compare precision modes, calibration strategies, desktop references, and imported hardware results."
              items={[
                "Side-by-side accuracy comparison",
                "Latency and throughput comparison",
                "Provenance-aware charts",
                "Reproducibility manifest diff",
              ]}
            />
          }
        />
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
