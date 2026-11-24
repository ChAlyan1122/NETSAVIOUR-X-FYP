import { useEffect, useState } from "react";
import { selectedObservation } from "./advanced-data.js";
import { api } from "./data.js";

export function useObservation(recent) {
  const [id, setId] = useState(selectedObservation);
  const [lookup, setLookup] = useState(null);
  const found = recent.find((row) => String(row.id) === id);
  const missing = id && !found ? id : "";

  useEffect(() => {
    const readLink = () => setId(selectedObservation());
    window.addEventListener("hashchange", readLink);
    return () => window.removeEventListener("hashchange", readLink);
  }, []);
  useEffect(() => {
    if (!missing) return;
    const number = Number(missing);
    let active = true;
    async function load() {
      try {
        if (!Number.isSafeInteger(number) || number < 1)
          throw new Error("Invalid observation number.");
        const result = await api(
          "observations?before_id=" + (number + 1) + "&limit=1",
        );
        const row = result.observations.find(
          (item) => String(item.id) === missing,
        );
        if (!row)
          throw new Error("Observation #" + missing + " could not be found.");
        if (active) setLookup({ id: missing, row });
      } catch (error) {
        if (active) setLookup({ id: missing, error: error.message });
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [missing]);
  const archived = missing && lookup?.id === missing ? lookup.row : null;
  const message =
    missing && !archived
      ? (lookup?.id === missing && lookup.error) ||
        "Loading the selected observation…"
      : "";
  return {
    id,
    setId,
    rows: archived ? [...recent, archived] : recent,
    message,
  };
}
