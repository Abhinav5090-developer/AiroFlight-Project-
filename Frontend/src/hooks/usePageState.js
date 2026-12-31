import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

function readValue(key, initialValue) {
    try {
        const saved = sessionStorage.getItem(key);

        return saved !== null
            ? JSON.parse(saved)
            : initialValue;
    } catch {
        return initialValue;
    }
}

export default function usePageState(name, initialValue) {

    const location = useLocation();

    const key = `airo-page:${location.key}:${location.pathname}:${name}`;

    const [entry, setEntry] = useState(() => ({
        key,
        value: readValue(key, initialValue),
    }));

    const value = entry.key === key
        ? entry.value
        : readValue(key, initialValue);

    useEffect(() => {
        if (entry.key === key) {
            sessionStorage.setItem(
                key,
                JSON.stringify(entry.value)
            );
        }
    }, [key, entry]);

    function setValue(next) {
        setEntry((old) => {

            const previous = old.key === key
                ? old.value
                : readValue(key, initialValue);

            return {
                key,
                value: typeof next === "function"
                    ? next(previous)
                    : next,
            };
        });
    }

    return [value, setValue];
}