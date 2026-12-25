"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Art } from "@/components/Art";
import { LoginFields } from "@/components/LoginFields";
import { signIn } from "@/lib/api";

export default function SignIn() {
  const router = useRouter();
  const queries = useQueryClient();
  const enter = useMutation({
    mutationFn: signIn,
    onSuccess: () => {
      queries.clear();
      router.push("/play");
    },
  });
  return (
    <main className="grid min-h-dvh content-center justify-items-center gap-8 bg-[url(/art/sky.webp)] bg-cover bg-bottom p-5 text-white">
      <Link href="/"><Art name="logo" alt="LEVELUP" sizes="260px" className="h-auto w-60" /></Link>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          enter.mutate({ name: String(form.get("name")), password: String(form.get("password")) });
        }}
        className="slate grid w-full max-w-md gap-6 p-7"
      >
        <h1 className="font-pixel text-3xl font-bold">Welcome back</h1>
        <LoginFields />
        <p role="alert" className="font-bold text-[#ffb3a3] empty:hidden">{enter.error?.message}</p>
        <button disabled={enter.isPending} className="gold-key mx-1">{enter.isPending ? "Opening the gate" : "Sign in"}</button>
        <p className="mt-2 leading-snug">New here? <Link href="/start" className="font-bold underline underline-offset-4">Create your character</Link></p>
      </form>
    </main>
  );
}
