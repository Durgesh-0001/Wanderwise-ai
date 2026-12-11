import { AgentLog } from "../models/AgentLog.js";
import { Trip } from "../models/Trip.js";
import { asyncHandler } from "../utils/asyncHandler.js";
import ErrorHandler from "../middleware/errorMiddleware.js";

// @desc    Get agent logs for a trip
// @route   GET /api/v1/agent-logs/trip/:tripId
// @access  Private
export const getAgentLogs = asyncHandler(async (req, res, next) => {
  const trip = await Trip.findById(req.params.tripId);
  if (!trip) {
    return next(new ErrorHandler("Trip not found.", 404));
  }
  if (trip.user.toString() !== req.user._id.toString()) {
    return next(new ErrorHandler("Not authorized to access this trip's agent logs.", 401));
  }

  const logs = await AgentLog.find({ trip: req.params.tripId }).sort({ createdAt: -1 });
  return res.status(200).json({
    success: true,
    count: logs.length,
    data: logs,
  });
});
