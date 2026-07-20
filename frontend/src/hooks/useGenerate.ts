import { useCallback } from 'react';
import { generateProject, editProject } from '@/services/api';
import { useAppStore } from '@/store/useAppStore';

/** Custom hook encapsulating the generate & edit pipeline with full state management. */
export function useGenerate() {
  const {
    setLoading,
    setCurrentProject,
    addRecentProject,
    addChatMessage,
    addNotification,
    setGenerationTime,
    aiProvider,
  } = useAppStore();

  const generate = useCallback(
    async (prompt: string, projectType: string) => {
      setLoading(true, 'Generating your project…');

      // Add user message to chat
      addChatMessage({ role: 'user', content: prompt });

      // Add pending assistant message
      addChatMessage({
        role: 'assistant',
        content: '⏳ Generating your project, please wait…',
      });

      try {
        const result = await generateProject(prompt, projectType, aiProvider);

        setCurrentProject(result.project);
        addRecentProject(result.project);
        setGenerationTime(result.generation_time_ms);

        // Update chat with the result
        addChatMessage({
          role: 'assistant',
          content: `✅ Project generated in ${result.generation_time_ms}ms! Your **${result.project.framework}** project is ready with ${result.project.file_count} files.`,
          project: result.project,
        });

        addNotification({
          type: 'success',
          title: 'Project Generated!',
          message: `${result.project.file_count} files created in ${result.generation_time_ms}ms`,
          duration: 4000,
        });

        return result;
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Generation failed';

        addChatMessage({
          role: 'assistant',
          content: `❌ Generation failed: ${message}`,
        });

        addNotification({
          type: 'error',
          title: 'Generation Failed',
          message,
          duration: 6000,
        });

        throw err;
      } finally {
        setLoading(false);
      }
    },
    [setLoading, setCurrentProject, addRecentProject, addChatMessage, addNotification, setGenerationTime, aiProvider],
  );

  const edit = useCallback(
    async (projectId: string, instruction: string, filePath?: string) => {
      setLoading(true, 'Applying edits…');
      addChatMessage({ role: 'user', content: `Edit: ${instruction}` });

      try {
        const result = await editProject(projectId, instruction, filePath, aiProvider);
        setCurrentProject(result.project);

        addChatMessage({
          role: 'assistant',
          content: `✅ Edit applied! ${result.changes_summary}`,
          project: result.project,
        });

        addNotification({ type: 'success', title: 'Edit Applied', duration: 3000 });
        return result;
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Edit failed';
        addChatMessage({ role: 'assistant', content: `❌ Edit failed: ${message}` });
        addNotification({ type: 'error', title: 'Edit Failed', message, duration: 5000 });
        throw err;
      } finally {
        setLoading(false);
      }
    },
    [setLoading, setCurrentProject, addChatMessage, addNotification, aiProvider],
  );

  return { generate, edit };
}
