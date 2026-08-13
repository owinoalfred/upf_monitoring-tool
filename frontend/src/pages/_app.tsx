import React from 'react';
import { AppProps } from 'next/app';
import Head from 'next/head';
import PWARegistration from '../components/PWARegistration';

export default function CustomApp({ Component, pageProps }: AppProps) {
  return (
    <>
      <Head>
        <title>UPF Automated Attendance System</title>
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
        <link rel="manifest" href="/manifest.json" />
        <meta name="theme-color" content="#1e3a8a" />
      </Head>
      <PWARegistration />
      <Component {...pageProps} />
    </>
  );
}
