// SPDX-License-Identifier: MIT

type ErrorType = new (message: string) => Error;

/** Every option present, once defaults are applied. */
export type Resolved<T> = { readonly [K in keyof T]-?: Exclude<T[K], undefined> };

/**
 * Accept only plain objects. Spreading anything else silently drops inherited
 * properties and getters. The second prototype test admits other realms.
 */
export function requirePlainObject(value: unknown, Failure: ErrorType): void {
  if (typeof value === 'object' && value !== null) {
    const prototype: unknown = Object.getPrototypeOf(value);
    if (prototype === null) return;
    if (Object.getPrototypeOf(prototype) === null && Object.hasOwn(prototype as object, 'isPrototypeOf')) return;
  }
  throw new Failure('options must be a plain object');
}

/** Reject unknown keys, so that a misspelled option cannot be ignored. */
export function requireKnownKeys(supplied: object, known: readonly string[], Failure: ErrorType): void {
  requirePlainObject(supplied, Failure);
  for (const key of Object.keys(supplied)) {
    if (!known.includes(key)) throw new Failure(`unknown option ${key}`);
  }
}

/** Merge caller options over defaults; unknown keys fail instead of being ignored. */
export function resolveOptions<T extends object>(defaults: T, supplied: Partial<T>, Failure: ErrorType): T {
  requireKnownKeys(supplied, Object.keys(defaults), Failure);
  const result = { ...defaults };
  for (const key of Object.keys(supplied) as (keyof T)[]) {
    const value = supplied[key];
    if (value !== undefined) result[key] = value as T[keyof T];
  }
  return result;
}

/** Check a runtime value, since JavaScript callers bypass the static types. */
export function finiteNumber(value: unknown, name: string, Failure: ErrorType): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) throw new Failure(`${name} must be finite`);
  return value;
}

export function requireBoolean(value: unknown, name: string, Failure: ErrorType): void {
  if (typeof value !== 'boolean') throw new Failure(`${name} must be boolean`);
}

export function requireChoice(value: unknown, choices: readonly string[], name: string, Failure: ErrorType): void {
  if (typeof value !== 'string' || !choices.includes(value)) {
    throw new Failure(`${name} must be one of ${choices.join(', ')}`);
  }
}
