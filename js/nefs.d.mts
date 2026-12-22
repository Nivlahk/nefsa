// Types for the NEFS 1.0 JavaScript implementation (nefs.mjs).

export declare const VERSION: string;
export declare const SPEC_VERSION: string;
/** Every assigned byte and its IPA spelling (194 entries, frozen in NEFS 1.0). */
export declare const TABLE: ReadonlyMap<number, string>;
export declare const TIE: string;
/** Affricates with a byte of their own: byte -> [stop byte, fricative byte]. */
export declare const AFFRICATE_BYTES: ReadonlyMap<number, readonly [number, number]>;
export declare const PLACES: readonly string[];
export declare const LENGTH_MARKS: readonly number[];
export declare const STRESS: readonly number[];
export declare const SEPARATOR: number;
export declare const TONES: readonly number[];
export declare const STEPS: readonly number[];
export declare const INTONATION: readonly number[];

export type Bytes = Uint8Array | ArrayLike<number>;
export type Role = "base" | "postfix" | "prefix" | "boundary" | "pitch_digit" | "pitch_note" | "effect" | "free";
export type Region = "silence" | "tone" | "diacritic" | "stress" | "effects" | "pitch" | "vowel" | "consonant";
/** [position in code points of the canonicalised input, symbol, kind] */
export type EncodeIssue = [number, string, "unmapped" | "tie lost"];
export type ValidityCode = "E_FREE" | "E_ORPHAN" | "E_DUP" | "E_SPLIT" | "E_PITCH" | "E_EFFECT" | "E_STRESS" | "E_TONE";
/** [byte index, code, explanation] */
export type Invalid = [number, ValidityCode, string];

export interface Features {
  byte: number;
  region: Region;
  class: string;
  voiced: boolean;
  /** consonants */
  place?: string;
  sonorant?: boolean;
  affricate?: boolean;
  lateral?: boolean;
  stop?: number;
  fricative?: number;
  /** vowels */
  height?: string;
  backness?: string;
  rounded?: boolean;
}

export declare function canonicalize(ipa: string): string;
export declare function encode(ipa: string): Uint8Array;
export declare function encodeReport(ipa: string): { bytes: Uint8Array; issues: EncodeIssue[] };
export declare function decode(bytes: Bytes): string;
export declare function decodeReport(bytes: Bytes): { ipa: string; invalid: Invalid[] };
export declare function canonicalIPA(ipa: string): string;
export declare function isLossless(ipa: string): boolean;
export declare function canonicalBytes(bytes: Bytes): Uint8Array;
export declare function validate(bytes: Bytes): Invalid[];
export declare function features(byte: number): Features;
export declare function classifyByte(byte: number): Region;
export declare function phonemeClass(byte: number): string;
export declare function isVoiced(byte: number): boolean;
export declare function place(byte: number): number;
export declare function manner(byte: number): number;
export declare function role(byte: number): Role;
export declare function toHex(bytes: Bytes): string;
export declare function fromHex(hex: string): Uint8Array;
