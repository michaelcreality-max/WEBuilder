const request = require("supertest");
const express = require("express");
const { describe, it, expect } = require("vitest");
const { issueToken, verifyToken } = require("../src/services/jwtService");

describe("jwtService", () => {
  it("issues and verifies a JWT", () => {
    const token = issueToken({ id: "user-1", email: "test@example.com", name: "Test", isAdmin: true });
    const payload = verifyToken(token);
    expect(payload.sub).toBe("user-1");
    expect(payload.email).toBe("test@example.com");
  });
});

