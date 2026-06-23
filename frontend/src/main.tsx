import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import "./index.css"
import Report from "./pages/Report"

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Report />
  </StrictMode>,
)
