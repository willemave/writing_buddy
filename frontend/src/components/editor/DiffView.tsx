import { useMemo } from "react";
import { diffWords } from "diff";
import { cn } from "@/lib/utils";
import { ScrollArea } from "@/components/ui/scroll-area";

interface DiffViewProps {
  originalText: string;
  revisedText: string;
  className?: string;
}

export function DiffView({
  originalText,
  revisedText,
  className,
}: DiffViewProps) {
  const diff = useMemo(() => {
    return diffWords(originalText, revisedText);
  }, [originalText, revisedText]);

  return (
    <ScrollArea className={cn("rounded-lg border", className)}>
      <div className="p-4 text-sm leading-relaxed">
        {diff.map((part, index) => (
          <span
            key={index}
            className={cn(
              part.added && "bg-green-100 text-green-800",
              part.removed && "bg-red-100 text-red-800 line-through"
            )}
          >
            {part.value}
          </span>
        ))}
      </div>
    </ScrollArea>
  );
}

interface SideBySideDiffProps {
  originalText: string;
  revisedText: string;
  originalLabel?: string;
  revisedLabel?: string;
  className?: string;
}

export function SideBySideDiff({
  originalText,
  revisedText,
  originalLabel = "Original",
  revisedLabel = "Revised",
  className,
}: SideBySideDiffProps) {
  return (
    <div className={cn("grid grid-cols-2 gap-4", className)}>
      <div>
        <h4 className="text-sm font-medium mb-2 text-muted-foreground">
          {originalLabel}
        </h4>
        <ScrollArea className="h-[400px] rounded-lg border bg-muted/30">
          <div className="p-4 text-sm leading-relaxed whitespace-pre-wrap">
            {originalText}
          </div>
        </ScrollArea>
      </div>
      <div>
        <h4 className="text-sm font-medium mb-2 text-muted-foreground">
          {revisedLabel}
        </h4>
        <ScrollArea className="h-[400px] rounded-lg border">
          <div className="p-4 text-sm leading-relaxed whitespace-pre-wrap">
            {revisedText}
          </div>
        </ScrollArea>
      </div>
    </div>
  );
}
