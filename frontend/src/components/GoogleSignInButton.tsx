import { useEffect, useRef } from 'react';

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: {
          initialize: (config: {
            client_id: string;
            callback: (response: { credential?: string }) => void;
          }) => void;
          renderButton: (
            parent: HTMLElement,
            options: {
              theme?: string;
              size?: string;
              text?: string;
            }
          ) => void;
        };
      };
    };
  }
}

interface GoogleSignInButtonProps {
  clientId: string | null;
  onCredential: (idToken: string) => void;
}

const GSI_SCRIPT_ID = 'google-identity-services-script';

export function GoogleSignInButton({
  clientId,
  onCredential,
}: GoogleSignInButtonProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!clientId || !containerRef.current) return;

    function renderGsiButton() {
      if (!clientId || !containerRef.current) return;
      const gsi = window.google?.accounts?.id;
      if (!gsi) return;
      gsi.initialize({
        client_id: clientId,
        callback: (res) => {
          if (res.credential) {
            onCredential(res.credential);
          }
        },
      });
      containerRef.current.innerHTML = '';
      gsi.renderButton(containerRef.current, {
        theme: 'outline',
        size: 'medium',
        text: 'signin_with',
      });
    }

    if (window.google?.accounts?.id) {
      renderGsiButton();
      return;
    }

    let script = document.getElementById(
      GSI_SCRIPT_ID
    ) as HTMLScriptElement | null;
    if (!script) {
      script = document.createElement('script');
      script.id = GSI_SCRIPT_ID;
      script.src = 'https://accounts.google.com/gsi/client';
      script.async = true;
      script.defer = true;
      document.head.appendChild(script);
    }
    script.addEventListener('load', renderGsiButton);
    return () => {
      script?.removeEventListener('load', renderGsiButton);
    };
  }, [clientId, onCredential]);

  if (!clientId) {
    return (
      <span className="auth-hint">
        Google Sign-In unconfigured (set GOOGLE_CLIENT_ID)
      </span>
    );
  }

  return <div ref={containerRef} aria-label="Sign in with Google" />;
}
