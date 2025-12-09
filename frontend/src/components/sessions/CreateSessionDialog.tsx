import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { sessionsApi } from "@/services/api";
import type { SessionCreate, ContentType } from "@/types/api";

interface CreateSessionDialogProps {
  onClose: () => void;
  onCreated: (sessionId: string) => void;
}

export function CreateSessionDialog({
  onClose,
  onCreated,
}: CreateSessionDialogProps) {
  const queryClient = useQueryClient();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [content, setContent] = useState("");
  const [contentType, setContentType] = useState<ContentType>("notes");

  const createMutation = useMutation({
    mutationFn: (data: SessionCreate) => sessionsApi.create(data),
    onSuccess: (session) => {
      queryClient.invalidateQueries({ queryKey: ["sessions"] });
      onCreated(session.id);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;

    createMutation.mutate({
      title: title.trim(),
      description: description.trim() || undefined,
      original_content: content.trim() || undefined,
      content_type: contentType,
    });
  };

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <div className="bg-background rounded-lg shadow-lg w-full max-w-2xl mx-4 max-h-[90vh] overflow-hidden">
        <form onSubmit={handleSubmit}>
          {/* Header */}
          <div className="p-6 border-b">
            <h2 className="text-xl font-semibold">New Writing Session</h2>
            <p className="text-sm text-muted-foreground mt-1">
              Start with notes to expand or paste existing writing to critique
            </p>
          </div>

          {/* Content */}
          <div className="p-6 space-y-4 overflow-y-auto max-h-[60vh]">
            <div>
              <label className="text-sm font-medium" htmlFor="title">
                Title
              </label>
              <Input
                id="title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Blog post about AI"
                className="mt-1"
                autoFocus
              />
            </div>

            <div>
              <label className="text-sm font-medium" htmlFor="description">
                Description (optional)
              </label>
              <Input
                id="description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Brief description of your writing project"
                className="mt-1"
              />
            </div>

            <div>
              <label className="text-sm font-medium">Content Type</label>
              <Tabs
                value={contentType}
                onValueChange={(v) => setContentType(v as ContentType)}
                className="mt-2"
              >
                <TabsList className="w-full">
                  <TabsTrigger value="notes" className="flex-1">
                    Notes / Outline
                  </TabsTrigger>
                  <TabsTrigger value="existing" className="flex-1">
                    Existing Writing
                  </TabsTrigger>
                </TabsList>
                <TabsContent value="notes" className="mt-4">
                  <p className="text-sm text-muted-foreground mb-2">
                    Enter bullet points, an outline, or rough notes. The AI will
                    expand them into polished prose.
                  </p>
                  <Textarea
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    placeholder="- Main point one&#10;- Supporting detail&#10;- Another key idea&#10;- Conclusion thoughts"
                    className="min-h-[200px] font-mono text-sm"
                  />
                </TabsContent>
                <TabsContent value="existing" className="mt-4">
                  <p className="text-sm text-muted-foreground mb-2">
                    Paste your existing draft to get feedback from multiple AI
                    critics.
                  </p>
                  <Textarea
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    placeholder="Paste your existing writing here..."
                    className="min-h-[200px]"
                  />
                </TabsContent>
              </Tabs>
            </div>
          </div>

          {/* Footer */}
          <div className="p-6 border-t flex justify-end gap-3">
            <Button type="button" variant="outline" onClick={onClose}>
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={!title.trim() || createMutation.isPending}
            >
              {createMutation.isPending ? "Creating..." : "Create Session"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
