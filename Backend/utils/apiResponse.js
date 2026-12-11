export const getCookieOptions = (expires) => {
  const isProd = process.env.NODE_ENV === "production";
  return {
    expires,
    httpOnly: true,
    secure: isProd,
    sameSite: isProd ? "none" : "lax",
  };
};

export const sendToken = (user, statusCode, message, res) => {
  const token = user.getJWTToken();
  const expireDays = Number(process.env.COOKIE_EXPIRE) || 7;
  const expires = new Date(Date.now() + expireDays * 24 * 60 * 60 * 1000);

  const safeUser = typeof user.toObject === "function" ? user.toObject() : { ...user };
  delete safeUser.password;
  delete safeUser.verificationCode;
  delete safeUser.verificationCodeExpire;
  delete safeUser.resetPasswordToken;
  delete safeUser.resetPasswordTokenExpire;

  res.status(statusCode).cookie("token", token, getCookieOptions(expires)).json({
    success: true,
    message,
    user: safeUser,
    token,
  });
};
