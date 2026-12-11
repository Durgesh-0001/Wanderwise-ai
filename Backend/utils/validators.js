import mongoose from "mongoose";

export const isValidObjectId = (id) => mongoose.Types.ObjectId.isValid(id);

export const validatePasswordStrength = (password) => {
  if (typeof password !== "string" || password.length < 8 || password.length > 16) {
    return "Password must be between 8 and 16 characters.";
  }
  return null;
};

export const normalizeEmail = (email) =>
  typeof email === "string" ? email.trim().toLowerCase() : "";

export const safeParseJson = async (response) => {
  const text = await response.text();
  if (!text) return {};
  try {
    return JSON.parse(text);
  } catch {
    return { message: text };
  }
};
