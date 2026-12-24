"use client";

import { Play } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import apiClient from "@/_libs/api/client";
import { parseApiError } from "@/_libs/api/error";
import { useProgramText, useT } from "@/_libs/i18n";
import { Button } from "@/_libs/ui/button";

interface Program {
  name: string;
  help: string;
  destructive: boolean;
}

export function Programs() {
  const t = useT();
  const programText = useProgramText();
  const [programs, setPrograms] = useState<Program[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState<string | null>(null);
  const [outputs, setOutputs] = useState<Record<string, string>>({});

  useEffect(() => {
    apiClient
      .get<Program[]>("programs/")
      .then(({ data }) => setPrograms(data))
      .catch((err) =>
        setError(
          err.response?.status === 403
            ? t("programs.adminOnly")
            : (parseApiError(err) ?? t("common.error")),
        ),
      );
  }, [t]);

  async function run(program: Program) {
    if (program.destructive && !window.confirm(t("programs.confirm"))) return;
    setRunning(program.name);
    try {
      const { data } = await apiClient.post(`programs/${program.name}/run/`);
      setOutputs((o) => ({ ...o, [program.name]: data.output || "OK" }));
      toast.success(
        `${programText(program.name, program.help)[0]}: ${t("programs.done")}`,
      );
    } catch (err) {
      const message = parseApiError(err) ?? t("common.error");
      setOutputs((o) => ({ ...o, [program.name]: message }));
      toast.error(message);
    } finally {
      setRunning(null);
    }
  }

  return (
    <div className="p-8 max-w-4xl">
      <h1 className="text-3xl font-bold mb-2">{t("programs.title")}</h1>
      <p className="text-zinc-500 mb-6">{t("programs.help")}</p>
      {error && <p className="text-red-600">{error}</p>}
      <div className="space-y-3">
        {programs?.map((program) => {
          const [name, help] = programText(program.name, program.help);
          return (
            <div key={program.name} className="bg-white p-5 rounded-lg shadow">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h2 className="font-semibold">{name}</h2>
                  <p className="text-sm text-zinc-500">{help}</p>
                </div>
                <Button
                  onClick={() => run(program)}
                  disabled={running !== null}
                  variant={program.destructive ? "destructive" : "default"}
                >
                  <Play className="size-4" />
                  {running === program.name
                    ? t("programs.running")
                    : t("programs.run")}
                </Button>
              </div>
              {outputs[program.name] && (
                <pre className="mt-3 max-h-48 overflow-auto rounded bg-zinc-100 p-3 text-xs whitespace-pre-wrap">
                  {outputs[program.name]}
                </pre>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
