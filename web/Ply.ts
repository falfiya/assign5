// Mirrors py/ply.py — the fields the models consume.
// The full 87-column list travels inside model.json; this type is the
// ergonomic subset the ui reads.

export type Ply = {
   lichess_id: string;
   features: Record<string, number>; // keyed by model.json's feature_columns
};
