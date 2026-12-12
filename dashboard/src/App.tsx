import { Route, Routes } from "react-router-dom";

import Layout from "./components/Layout";
import Benchmarks from "./pages/Benchmarks";
import Calibration from "./pages/Calibration";
import Compilation from "./pages/Compilation";
import Datasets from "./pages/Datasets";
import Deployment from "./pages/Deployment";
import Experiments from "./pages/Experiments";
import Hardware from "./pages/Hardware";
import Models from "./pages/Models";
import Overview from "./pages/Overview";
import Quantization from "./pages/Quantization";
import Reports from "./pages/Reports";
import Settings from "./pages/Settings";
import Training from "./pages/Training";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Overview />} />
        <Route path="models" element={<Models />} />
        <Route path="datasets" element={<Datasets />} />
        <Route path="training" element={<Training />} />
        <Route path="calibration" element={<Calibration />} />
        <Route path="quantization" element={<Quantization />} />
        <Route path="compilation" element={<Compilation />} />
        <Route path="deployment" element={<Deployment />} />
        <Route path="benchmarks" element={<Benchmarks />} />
        <Route path="experiments" element={<Experiments />} />
        <Route path="reports" element={<Reports />} />
        <Route path="hardware" element={<Hardware />} />
        <Route path="settings" element={<Settings />} />
      </Route>
    </Routes>
  );
}
