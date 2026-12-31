import { Moon, Sun } from "lucide-react";
import { useTheme } from "../context/useTheme";
import "../styles/Theme.css";

export default function ThemeToggle({ className = "" }) {
    const { theme, toggleTheme } = useTheme();
    const nextTheme = theme === "dark" ? "light" : "dark";

    return (
        <button
            className={`theme-toggle ${className}`.trim()}
            type="button"
            onClick={toggleTheme}
            aria-label={`Switch to ${nextTheme} mode`}
            aria-pressed={theme === "dark"}
            title={`Switch to ${nextTheme} mode`}
        >
            {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
            <span>{theme === "dark" ? "Light mode" : "Dark mode"}</span>
        </button>
    );
}
