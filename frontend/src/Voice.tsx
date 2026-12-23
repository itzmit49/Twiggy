import { useEffect, useRef, useState } from "react";
import { Mic, Volume2, Square } from "lucide-react";

export function Voice({
  onTranscript,
  answer,
}: {
  onTranscript: (s: string) => void;
  answer: string;
}) {
  const Recognition =
    (window as any).SpeechRecognition ||
    (window as any).webkitSpeechRecognition;
  const rec = useRef<any>(null);
  const [active, setActive] = useState(false);
  const [error, setError] = useState("");
  useEffect(
    () => () => {
      rec.current?.abort();
      window.speechSynthesis?.cancel();
    },
    [],
  );
  function toggle() {
    if (active) {
      rec.current?.stop();
      return;
    }
    try {
      const r = (rec.current = new Recognition());
      r.lang = "en-IN";
      r.interimResults = true;
      r.onresult = (e: any) =>
        onTranscript(
          Array.from(e.results, (x: any) => x[0].transcript).join(" "),
        );
      r.onend = () => setActive(false);
      r.onerror = (event: any) => {
        setActive(false);
        setError(
          event.error === "not-allowed"
            ? "Microphone permission denied. You can type instead."
            : "Dictation unavailable. Please type.",
        );
      };
      setError("");
      setActive(true);
      r.start();
    } catch {
      setActive(false);
      setError("Dictation unavailable. Please type.");
    }
  }
  return (
    <>
      {Recognition && (
        <button
          type="button"
          title="Dictate an editable message"
          aria-label={active ? "Stop dictation" : "Dictate"}
          aria-pressed={active}
          onClick={toggle}
        >
          {active ? <Square size={17} /> : <Mic size={17} />}
        </button>
      )}
      {error && <small role="alert">{error}</small>}
      {answer && window.speechSynthesis && (
        <>
          <button
            type="button"
            aria-label="Read response"
            onClick={() => {
              speechSynthesis.cancel();
              speechSynthesis.speak(new SpeechSynthesisUtterance(answer));
            }}
          >
            <Volume2 size={17} />
          </button>
          <button
            type="button"
            aria-label="Stop playback"
            onClick={() => speechSynthesis.cancel()}
          >
            <Square size={17} />
          </button>
        </>
      )}
    </>
  );
}
