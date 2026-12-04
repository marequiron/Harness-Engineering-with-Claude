import { getUser } from "./users";

test("returns the requested user", () => {
  expect(getUser("1").id).toBe("1");
});
