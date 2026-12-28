export const formatCount = (value: number) => value.toLocaleString("en-IN");
export const formatPercent = (value: number | null | undefined) => value == null ? "—" : `${value.toFixed(2)}%`;
export const formatSalary = (value: number | null | undefined) => value == null ? "—" : `₹${value.toLocaleString("en-IN", {minimumFractionDigits: 2, maximumFractionDigits: 2})} LPA`;
export const formatDecimal = (value: number | null | undefined, digits = 2) => value == null ? "—" : value.toFixed(digits);
