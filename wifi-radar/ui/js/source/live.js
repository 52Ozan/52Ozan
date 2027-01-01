// Readings from the local program, as a stream of JSON lines.
export class LiveSource { kind = 'live'; constructor(key) { this.key = key; } }
