/**
 * Computes structural diffs between beforeSnapshot and afterSnapshot activity lists.
 */
export const DiffService = {
  calculateDiff(beforeSnapshot = {}, afterSnapshot = {}) {
    const beforeActivities = Array.isArray(beforeSnapshot.activities)
      ? beforeSnapshot.activities
      : [];
    const afterActivities = Array.isArray(afterSnapshot.activities)
      ? afterSnapshot.activities
      : [];

    const getKey = (act) =>
      act?._id ? String(act._id) : `${act?.title || ""}::${act?.dayNumber || ""}`;

    const beforeById = new Map();
    for (const act of beforeActivities) {
      beforeById.set(getKey(act), act);
    }

    const afterById = new Map();
    for (const act of afterActivities) {
      afterById.set(getKey(act), act);
    }

    const added = [];
    const updated = [];
    const removed = [];

    for (const act of afterActivities) {
      const key = getKey(act);
      const prev = beforeById.get(key);
      if (!prev) {
        added.push(act);
      } else if (
        prev.dayNumber !== act.dayNumber ||
        prev.timeSlot !== act.timeSlot ||
        prev.time !== act.time ||
        prev.title !== act.title ||
        prev.status !== act.status
      ) {
        updated.push({ before: prev, after: act });
      }
    }

    for (const act of beforeActivities) {
      const key = getKey(act);
      if (!afterById.has(key)) {
        removed.push(act);
      }
    }

    return { added, updated, removed };
  },
};
